#!/usr/bin/env python3
'''Move netconsole (kernel crash logging) out of the early module list and into a NetworkManager dispatcher hook.

netconsole loaded at boot can start before the wired port is up, and then never reaches the network.
This script removes the early load and installs a dispatcher hook that loads netconsole only on the
'up' event of the port named in the node's own netconsole options file. The port name and all addresses
are read from that file on the node; none is written in this repo, and no address is printed.

Default mode is a dry run that changes nothing. --apply makes the change (needs administrator rights).
--undo restores the module list byte for byte from the backup and removes the hook.
Kernel messages sent before the network is up are no longer sent after --apply.
'''
import argparse
import json
import os
import re
import shlex
import stat
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK_NAME = 'netconsole-after-network'
MODULE_NAME = b'netconsole'
MANIFEST_NAME = 'manifest.json'
DEFAULT_MODULES_DIR = '/etc/modules-load.d'
DEFAULT_STATE_DIR = os.path.join(HERE, 'netconsole_after_network_state')
NOTE = 'Kernel messages sent before the network is up will no longer be sent after --apply.'

HOOK_TEMPLATE = '''#!/bin/sh
# Written by scripts/netconsole_after_network.py. NetworkManager runs this on each event
# with $1 = interface and $2 = action. netconsole loads only when the port named in the
# node's netconsole options comes up.
IFACE_WANTED=__PORT__
[ "$1" = "$IFACE_WANTED" ] || exit 0
[ "$2" = "up" ] || exit 0
if modprobe netconsole; then
    logger -t netconsole-after-network "netconsole loaded after $1 came up"
    exit 0
fi
logger -t netconsole-after-network "modprobe netconsole failed after $1 came up"
exit 1
'''


def parse_netconsole_device(options_text):
    '''Return the port name from the first netconsole= address part, or None. Never returns an address.'''
    match = re.search(r'(?:^|[\s,])netconsole=(\S+)', options_text, re.M)
    if match is None:
        return None
    first_part = match.group(1).split(',')[0]
    if '/' not in first_part:
        return None
    device = first_part.split('/', 1)[1].strip()
    return device or None


def has_rights():
    geteuid = getattr(os, 'geteuid', None)
    return geteuid is not None and geteuid() == 0


def read_bytes(path):
    with open(path, 'rb') as handle:
        return handle.read()


def find_module_file(modules_dir):
    '''Return the first .conf file in modules_dir that lists netconsole on its own line, or None.'''
    if not os.path.isdir(modules_dir):
        return None
    for name in sorted(os.listdir(modules_dir)):
        path = os.path.join(modules_dir, name)
        if not name.endswith('.conf') or not os.path.isfile(path):
            continue
        if any(line.strip() == MODULE_NAME for line in read_bytes(path).splitlines()):
            return path
    return None


def strip_module_bytes(data):
    return b''.join(line for line in data.splitlines(True) if line.strip() != MODULE_NAME)


def build_hook(port):
    return HOOK_TEMPLATE.replace('__PORT__', shlex.quote(port)).encode('utf-8')


def hook_matches(path, content):
    return os.path.isfile(path) and read_bytes(path) == content


def atomic_write(path, data, mode):
    '''Write data to a temporary file in the same folder, set its mode, then rename it over path.'''
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix='.netconsole-after-network-')
    try:
        with os.fdopen(fd, 'wb') as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def current_mode(path, default):
    return stat.S_IMODE(os.stat(path).st_mode) if os.path.exists(path) else default


def backup_path(state_dir, module_file):
    return os.path.join(state_dir, os.path.basename(module_file) + '.bak')


def manifest_path(state_dir):
    return os.path.join(state_dir, MANIFEST_NAME)


def load_manifest(state_dir):
    path = manifest_path(state_dir)
    if not os.path.isfile(path):
        return None
    with open(path, 'r', encoding='utf-8') as handle:
        return json.load(handle)


def save_manifest(state_dir, manifest):
    os.makedirs(state_dir, exist_ok=True)
    data = (json.dumps(manifest, indent=2) + '\n').encode('utf-8')
    atomic_write(manifest_path(state_dir), data, 0o600)


def load_device(args):
    '''Return (port, None), or (None, exit code) after printing why nothing will be done.'''
    try:
        options_text = read_bytes(args.options_file).decode('utf-8', 'replace')
    except OSError as error:
        print('Cannot read netconsole options file %s (%s). Nothing changed.' % (args.options_file, error.strerror))
        return None, 2
    port = parse_netconsole_device(options_text)
    if port is None:
        print('No netconsole= entry naming a port was found in %s. This node is left alone. Nothing changed.' % args.options_file)
        return None, 0
    return port, None


def hook_location(args):
    return os.path.join(args.hook_dir, HOOK_NAME)


def do_dry_run(args):
    port, code = load_device(args)
    if port is None:
        return code
    hook_file = hook_location(args)
    content = build_hook(port)
    module = find_module_file(args.modules_dir)
    manifest = load_manifest(args.state_dir)
    if module is None:
        if manifest is None:
            print('No early netconsole load found in %s: --apply would change nothing.' % args.modules_dir)
            return 0
        if hook_matches(hook_file, content):
            print('Already applied: netconsole loads from the hook on the up event of %s. --apply would change nothing.' % port)
            return 0
    print('DRY RUN: no file is changed. Run --apply as administrator to make these changes.')
    if module is not None:
        print('Would remove the netconsole line from %s (backup kept in %s, not in the module folder).' % (module, args.state_dir))
    print('Would write hook %s: it runs modprobe netconsole only on the up event of %s.' % (hook_file, port))
    print(NOTE)
    return 0


def do_apply(args, rights):
    if not rights():
        print('--apply needs administrator rights to change %s and %s. Run it as root, for example with sudo. Nothing changed.' % (args.modules_dir, args.hook_dir))
        return 2
    if not os.path.isdir(args.hook_dir):
        print('Hook folder %s does not exist. Nothing changed.' % args.hook_dir)
        return 2
    port, code = load_device(args)
    if port is None:
        return code
    hook_file = hook_location(args)
    content = build_hook(port)
    module = find_module_file(args.modules_dir)
    manifest = load_manifest(args.state_dir)
    if module is None:
        if manifest is None:
            print('No early netconsole load found in %s: nothing to move. Nothing changed.' % args.modules_dir)
            return 0
        if hook_matches(hook_file, content):
            print('Already applied: netconsole loads from the hook on the up event of %s. Nothing changed.' % port)
            return 0
        atomic_write(hook_file, content, 0o755)
        print('Hook %s was missing or out of date and has been rewritten.' % hook_file)
        print(NOTE)
        return 0
    if manifest is not None:
        print('A backup from an earlier --apply is in %s. Run --undo first. Nothing changed.' % args.state_dir)
        return 2
    os.makedirs(args.state_dir, exist_ok=True)
    original = read_bytes(module)
    mode = current_mode(module, 0o644)
    atomic_write(backup_path(args.state_dir, module), original, 0o600)
    save_manifest(args.state_dir, {'module_file': module, 'hook_file': hook_file})
    atomic_write(module, strip_module_bytes(original), mode)
    atomic_write(hook_file, content, 0o755)
    print('Removed the netconsole line from %s. Backup kept in %s.' % (module, args.state_dir))
    print('Wrote hook %s: it runs modprobe netconsole only on the up event of %s.' % (hook_file, port))
    print(NOTE)
    return 0


def do_undo(args, rights):
    if not rights():
        print('--undo needs administrator rights to restore %s. Run it as root, for example with sudo. Nothing changed.' % args.modules_dir)
        return 2
    manifest = load_manifest(args.state_dir)
    if manifest is None or not os.path.isfile(backup_path(args.state_dir, manifest['module_file'])):
        print('No backup found in %s, so nothing can be restored. Nothing changed.' % args.state_dir)
        return 2
    module = manifest['module_file']
    original = read_bytes(backup_path(args.state_dir, module))
    atomic_write(module, original, current_mode(module, 0o644))
    hook_file = manifest.get('hook_file')
    if hook_file and os.path.lexists(hook_file):
        os.unlink(hook_file)
    os.unlink(backup_path(args.state_dir, module))
    os.unlink(manifest_path(args.state_dir))
    print('Restored %s byte for byte from the backup. Removed the hook %s.' % (module, hook_file))
    return 0


def parse_args(argv):
    parser = argparse.ArgumentParser(description='Move netconsole from the early module list into a NetworkManager up-event hook.')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--apply', action='store_true', help='make the change (needs administrator rights)')
    mode.add_argument('--undo', action='store_true', help='restore the old setup from the backup')
    parser.add_argument('--modules-dir', default=DEFAULT_MODULES_DIR, help='module-load folder (default %(default)s)')
    parser.add_argument('--hook-dir', required=True, help='NetworkManager dispatcher folder')
    parser.add_argument('--options-file', required=True, help='this node netconsole options file; the port name is read from it')
    parser.add_argument('--state-dir', default=DEFAULT_STATE_DIR, help='folder for the backup and manifest, outside the module folder')
    return parser.parse_args(argv)


def main(argv=None, rights=has_rights):
    args = parse_args(argv)
    if args.undo:
        return do_undo(args, rights)
    if args.apply:
        return do_apply(args, rights)
    return do_dry_run(args)


if __name__ == '__main__':
    sys.exit(main())
