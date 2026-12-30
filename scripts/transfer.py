"""Portable private-project backup. ZIP archives are NOT encrypted.

Keep archives in private storage. Secret screening is a precaution, not a
guarantee. Stop all project writers before packing; hashes detect corruption,
not authenticity or a maliciously rewritten manifest.
"""
import argparse
import ctypes
import hashlib
import json
import os
import platform
from pathlib import Path
import re
import shutil
import stat
import sys
import tempfile
import zipfile
import zlib

from common import FOLDERS

CHECKOUT = Path(__file__).resolve().parents[1]
EXCLUDED = {'.git', '.venv', '__pycache__'}
SECRET = re.compile(rb'(?:sk-[A-Za-z0-9_-]{20,}|msy_[A-Za-z0-9_-]{20,}|'
                    rb'gh[pousr]_[A-Za-z0-9]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)')
RESERVED = re.compile(r'^(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)', re.I)


class TransferError(Exception):
    """Safe error without private file contents."""


def safe_name(name):
    if not isinstance(name, str) or not name or '\\' in name:
        raise TransferError('Unsafe archive path.')
    for part in name.split('/'):
        if (part in ('', '.', '..') or part[-1:] in (' ', '.') or
                any(ord(c) < 32 or c in ':<>"|?*' for c in part) or RESERVED.match(part)):
            raise TransferError('Unsafe archive path.')
    return name


def checked_path(value):
    # Inspect lexical ancestors before resolve(), which would hide symlinks.
    path = Path(os.path.abspath(value))
    for item in (path, *path.parents):
        try:
            info = item.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise TransferError('Links and junctions are not supported.')
    return path


def credential_name(name):
    lower = name.lower()
    return lower == '.env' or lower.startswith('.env.') or lower.endswith(('.key', '.pem'))


def check_private_name(name):
    if any(credential_name(part) for part in name.split('/')):
        raise TransferError('Credential filenames are not allowed in backups.')
    if '.workflow.lock' in name.split('/'):
        raise TransferError('Project lock present; stop project writers before backup.')


def scan_secret(data):
    if SECRET.search(data):
        raise TransferError('Potential credential detected; backup refused.')


def file_inventory(source):
    paths = []
    for directory, folders, files in os.walk(source, followlinks=False):
        # Even excluded links are rejected; do not silently traverse reparse points.
        for name in folders + files:
            path = checked_path(Path(directory) / name)
            if name == '.workflow.lock':
                raise TransferError('Project lock present; stop project writers before backup.')
            if name in EXCLUDED:
                continue
            relative = safe_name(path.relative_to(source).as_posix())
            check_private_name(relative)
            if not path.is_dir():
                if not stat.S_ISREG(path.stat().st_mode):
                    raise TransferError('Only regular files are supported.')
                paths.append((relative, path))
        folders[:] = [name for name in folders if name not in EXCLUDED]
    return sorted(paths)


def _pack(source, output):
    source, output = checked_path(source), checked_path(output)
    if source == CHECKOUT or CHECKOUT in source.parents or source in CHECKOUT.parents:
        raise TransferError('Keep private projects outside the checkout.')
    if not source.is_dir():
        raise TransferError('Source must be an existing directory.')
    if source == output or source in output.parents:
        raise TransferError('Archive must be outside the source directory.')
    if output.exists() or not output.parent.is_dir():
        raise TransferError('Archive must not exist and its parent must exist.')
    inventory = file_inventory(source)
    fd, temporary = tempfile.mkstemp(prefix='.backup-', suffix='.zip', dir=output.parent)
    os.close(fd)
    temporary = Path(temporary)
    try:
        records = []
        with zipfile.ZipFile(temporary, 'w', compression=zipfile.ZIP_DEFLATED,
                             allowZip64=True) as archive:
            for name, path in inventory:
                checked_path(path)
                digest, size = hashlib.sha256(), 0
                sample = bytearray()
                with path.open('rb') as stream, archive.open('payload/' + name, 'w', force_zip64=True) as target:
                    for block in iter(lambda: stream.read(1024 * 1024), b''):
                        if len(sample) < 1024 * 1024:
                            sample.extend(block[:1024 * 1024 - len(sample)])
                        target.write(block)
                        digest.update(block)
                        size += len(block)
                scan_secret(sample)
                records.append({'path': name, 'size': size, 'sha256': digest.hexdigest()})
            archive.writestr('manifest.json', json.dumps({'schema': 1, 'files': records},
                                                       ensure_ascii=True, indent=2))
        if file_inventory(source) != inventory:
            raise TransferError('Source inventory changed during backup; retry after stopping writers.')
        verify(temporary)
        # Hard-link publication is atomic and refuses an existing output on all platforms.
        os.link(temporary, output)
        return {'file_count': len(records), 'encrypted': False}
    finally:
        temporary.unlink(missing_ok=True)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise TransferError('Duplicate manifest field.')
        result[key] = value
    return result


def inspect_archive(archive):
    infos, folded = {}, set()
    for info in archive.infolist():
        name = safe_name(info.orig_filename)
        if name != info.filename:
            raise TransferError('Unsafe archive path.')
        mode = info.external_attr >> 16
        if name.casefold() in folded or info.is_dir() or stat.S_ISLNK(mode):
            raise TransferError('Duplicate, directory or symlink ZIP entry.')
        if stat.S_IFMT(mode) not in (0, stat.S_IFREG) or info.flag_bits & 1:
            raise TransferError('Unsupported ZIP entry.')
        folded.add(name.casefold())
        infos[name] = info
    manifest_info = infos.get('manifest.json')
    if manifest_info is None or manifest_info.file_size > 16 * 1024 * 1024:
        raise TransferError('Missing or oversized manifest.')
    manifest = json.loads(archive.read(manifest_info), object_pairs_hook=unique_object)
    if (not isinstance(manifest, dict) or set(manifest) != {'schema', 'files'} or
            manifest['schema'] != 1 or not isinstance(manifest['files'], list)):
        raise TransferError('Unsupported manifest.')
    expected, seen = {'manifest.json'}, set()
    for record in manifest['files']:
        if not isinstance(record, dict) or set(record) != {'path', 'size', 'sha256'}:
            raise TransferError('Invalid manifest record.')
        name = safe_name(record['path'])
        check_private_name(name)
        if name.casefold() in seen:
            raise TransferError('Duplicate manifest path.')
        seen.add(name.casefold())
        size, digest = record['size'], record['sha256']
        if type(size) is not int or size < 0 or not isinstance(digest, str) or not re.fullmatch('[0-9a-f]{64}', digest):
            raise TransferError('Invalid size or hash in manifest.')
        member = 'payload/' + name
        if member not in infos or infos[member].file_size != size:
            raise TransferError('Archive does not match manifest.')
        expected.add(member)
    if set(infos) != expected:
        raise TransferError('Unexpected archive entries.')
    # Reject file/directory collisions, including aliases on Windows.
    for name in seen:
        parts = name.split('/')
        if any('/'.join(parts[:i]) in seen for i in range(1, len(parts))):
            raise TransferError('Conflicting archive paths.')
    return manifest['files']


def read_payload(archive, record, target=None):
    digest, size, sample = hashlib.sha256(), 0, bytearray()
    with archive.open('payload/' + record['path']) as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            size += len(block)
            if size > record['size']:
                raise TransferError('Payload size mismatch.')
            digest.update(block)
            if len(sample) < 1024 * 1024:
                sample.extend(block[:1024 * 1024 - len(sample)])
            if target is not None:
                target.write(block)
    if size != record['size'] or digest.hexdigest() != record['sha256']:
        raise TransferError('Payload hash mismatch.')
    scan_secret(sample)


def _verify(path):
    with zipfile.ZipFile(checked_path(path)) as archive:
        records = inspect_archive(archive)
        for record in records:
            read_payload(archive, record)
    return {'file_count': len(records), 'encrypted': False}


def _restore(path, destination):
    path, destination = checked_path(path), checked_path(destination)
    if destination.exists() or not destination.parent.is_dir():
        raise TransferError('Destination must not exist and its parent must exist.')
    if destination == CHECKOUT or CHECKOUT in destination.parents:
        raise TransferError('Restore private projects outside the checkout.')
    staging = Path(tempfile.mkdtemp(prefix='.restore-', dir=destination.parent))
    try:
        with zipfile.ZipFile(path) as archive:
            records = inspect_archive(archive)
            for record in records:
                target = staging.joinpath(*record['path'].split('/'))
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open('xb') as stream:
                    read_payload(archive, record, stream)
        # Read back the actual restored bytes before publishing the directory.
        for record in records:
            target = staging.joinpath(*record['path'].split('/'))
            digest = hashlib.sha256()
            with target.open('rb') as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b''):
                    digest.update(block)
            if target.stat().st_size != record['size'] or digest.hexdigest() != record['sha256']:
                raise TransferError('Restored file verification failed.')
        restore_workflow_folders(staging, records)
        checked_path(destination)
        if destination.exists():
            raise TransferError('Destination already exists.')
        publish_directory(staging, destination)
        return {'file_count': len(records), 'encrypted': False}
    finally:
        if staging.exists():
            shutil.rmtree(staging)


def restore_workflow_folders(staging, records):
    """Recreate the schema-1 workspace skeleton without changing project state.

    Candidates come exclusively from validated relative manifest paths. JSON is
    data: no private Python modules or other project code are imported/executed.
    Unrelated project.json files remain ordinary backup payloads.
    """
    for record in records:
        relative = safe_name(record['path'])
        if relative.split('/')[-1] != 'project.json':
            continue
        project_file = staging.joinpath(*relative.split('/'))
        try:
            state = json.loads(project_file.read_text(encoding='utf-8'))
        except (ValueError, UnicodeError):
            continue
        if not isinstance(state, dict) or type(state.get('schema')) is not int or state['schema'] != 1:
            continue
        for folder in FOLDERS:
            project_file.parent.joinpath(*safe_name(folder).split('/')).mkdir(exist_ok=True)


def publish_directory(source, destination):
    """Atomic rename without replacement, including a concurrent empty directory.

    POSIX os.rename alone can replace an empty destination. Use the native
    exclusive rename on Linux/macOS; fail closed on unsupported platforms.
    ctypes is part of the standard library, with no external dependency.
    """
    if os.name == 'nt':
        os.rename(source, destination)  # Windows rename never replaces a target.
        return
    system = platform.system()
    libc = ctypes.CDLL(None, use_errno=True)
    if system == 'Linux' and hasattr(libc, 'renameat2'):
        rename = libc.renameat2
        rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
        rename.restype = ctypes.c_int
        result = rename(-100, os.fsencode(source), -100, os.fsencode(destination), 1)
    elif system == 'Darwin' and hasattr(libc, 'renamex_np'):
        rename = libc.renamex_np
        rename.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint]
        rename.restype = ctypes.c_int
        result = rename(os.fsencode(source), os.fsencode(destination), 4)
    else:
        raise TransferError('Atomic exclusive restore is unsupported on this platform.')
    if result:
        raise OSError(ctypes.get_errno(), 'Exclusive restore publication failed.')


def guarded(function, *args):
    try:
        return function(*args)
    except TransferError:
        raise
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, zipfile.BadZipFile,
            EOFError, NotImplementedError, zlib.error) as exc:
        raise TransferError('Transfer failed: invalid archive or filesystem operation.') from exc


def pack(source, output):
    return guarded(_pack, source, output)


def verify(path):
    return guarded(_verify, path)


def restore(path, destination):
    return guarded(_restore, path, destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    command = commands.add_parser('pack')
    command.add_argument('source')
    command.add_argument('--out', required=True)
    command = commands.add_parser('verify')
    command.add_argument('archive')
    command = commands.add_parser('restore')
    command.add_argument('archive')
    command.add_argument('--to', required=True)
    args = parser.parse_args()
    try:
        if args.command == 'pack':
            result = pack(args.source, args.out)
        elif args.command == 'verify':
            result = verify(args.archive)
        else:
            result = restore(args.archive, args.to)
    except TransferError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result))
    print('Backup is NOT encrypted. Keep it in private storage.', file=sys.stderr)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
