#!/usr/bin/env python3
'''Load netconsole (kernel crash logging) only after the wired port is up.

Operator command for a node that already has netconsole set up. Without --apply it only prints
the changes it would make. --apply (needs administrator rights) backs up the modules-load file
that lists netconsole, installs a NetworkManager dispatcher hook that runs modprobe netconsole
only on the 'up' event of the port named in the node's netconsole options file, and removes the
early load line. --undo restores the backed-up file byte for byte and removes the hook.

The port name is read from the options file on the node. No address and no port name is written
in this repo. Kernel messages sent before the network is up are no longer sent after --apply.
Standard library only.
'''
import argparse
import json
import os
import re
import shlex
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK_NAME = 'netconsole-after-network'
MODULE_LINE = b'netconsole'
MANIFEST = 'manifest.json'
DEFAULT_MODULES_DIR = '/etc/modules-load.d'
DEFAULT_DISPATCHER_DIR = '/etc/NetworkManager/dispatcher.d'
DEFAULT_OPTIONS_FILE = '/etc/modprobe.d/netconsole.conf'
DEFAULT_STATE_DIR = os.path.join(HERE, 'netconsole_after_network_state')
PORT_RE = re.compile(r'^[A-Za-z0-9._-]+$')
NOTE = 'Kernel messages sent before the network is up are no longer sent after --apply.'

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


def read_bytes(path):
    with open(path, 'rb') as handle:
        return handle.read()


def find_module_file(modules_dir):
    '''Name of the first .conf file in modules_dir that lists netconsole on its own line, or None.'''
    if not os.path.isdir(modules_dir):
        return None
    for name in sorted(os.listdir(modules_dir)):
        path = os.path.join(modules_dir, name)
        if not name.endswith('.conf') or not os.path.isfile(path):
            continue
        if any(line.strip() == MODULE_LINE for line in read_bytes(path).splitlines()):
            return name
    return None


def strip_module(data):
    return b''.join(line for line in data.splitlines(True) if line.strip() != MODULE_LINE)


def build_hook(port):
    return HOOK_TEMPLATE.replace('__PORT__', shlex.quote(port)).encode('utf-8')


def atomic_write(path, data, mode):
    '''Write data to a temp file in the same folder, set its mode, then rename it over path.'''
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
            os.remove(tmp)
        raise


def nearest_existing(path):
    while not os.path.exists(path) and os.path.dirname(path) != path:
        path = os.path.dirname(path)
    return path


def default_writable(path):
    return os.access(nearest_existing(path), os.W_OK)


def load_manifest(state_dir):
    path = os.path.join(state_dir, MANIFEST)
    if not os.path.isfile(path):
        return None
    with open(path, 'r', encoding='utf-8') as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError('the state record is not a JSON object')
    return data


def apply_change(args, out, writable, port, module_name, hook_path, hook_data, hook_needed):
    state_dir = args.state_dir
    backup_dir = os.path.join(state_dir, 'backup')
    backup_path = os.path.join(backup_dir, module_name) if module_name else None
    manifest_path = os.path.join(state_dir, MANIFEST)
    modules_path = os.path.join(args.modules_dir, module_name) if module_name else None
    checks = []
    if module_name:
        checks.append(('modules folder', args.modules_dir))
    if hook_needed:
        checks.append(('dispatcher folder', args.dispatcher_dir))
    checks.append(('state folder', state_dir))
    blocked = [label for label, folder in checks if not writable(folder)]
    if blocked:
        missing = ' and the '.join(blocked)
        out('--apply needs administrator rights: cannot write to the ' + missing + '. Run it again with sudo. Nothing was changed.')
        return 1
    if backup_path and os.path.exists(backup_path):
        out('A backup already exists at ' + backup_path + ': refusing to overwrite the original. Nothing was changed.')
        return 1
    original = read_bytes(modules_path) if module_name else None
    os.makedirs(backup_dir, exist_ok=True)
    if module_name:
        atomic_write(backup_path, original, 0o644)
    if not os.path.exists(manifest_path):
        record = {'modules_file': module_name, 'hook': HOOK_NAME}
        atomic_write(manifest_path, json.dumps(record).encode('utf-8'), 0o644)
    if hook_needed:
        os.makedirs(args.dispatcher_dir, exist_ok=True)
        atomic_write(hook_path, hook_data, 0o755)
    if module_name:
        atomic_write(modules_path, strip_module(original), os.stat(modules_path).st_mode & 0o777)
    out('Done. Restart the node to prove it. Run with --undo to put the old setup back.')
    return 0


def undo(args, out, writable):
    state_dir = args.state_dir
    manifest = load_manifest(state_dir)
    if manifest is None:
        out('Nothing to undo: there is no record of an --apply in ' + state_dir + '. Nothing was changed.')
        return 1
    module_name = manifest.get('modules_file')
    backup_path = os.path.join(state_dir, 'backup', module_name) if module_name else None
    hook_path = os.path.join(args.dispatcher_dir, HOOK_NAME)
    if backup_path and not os.path.isfile(backup_path):
        out('The backup ' + backup_path + ' is missing, so the original cannot be restored byte for byte. Nothing was changed.')
        return 1
    checks = []
    if module_name:
        checks.append(('modules folder', args.modules_dir))
    if os.path.exists(hook_path):
        checks.append(('dispatcher folder', args.dispatcher_dir))
    checks.append(('state folder', state_dir))
    blocked = [label for label, folder in checks if not writable(folder)]
    if blocked:
        missing = ' and the '.join(blocked)
        out('--undo needs administrator rights: cannot write to the ' + missing + '. Run it again with sudo. Nothing was changed.')
        return 1
    if module_name:
        atomic_write(os.path.join(args.modules_dir, module_name), read_bytes(backup_path), 0o644)
    if os.path.exists(hook_path):
        os.remove(hook_path)
    if backup_path:
        os.remove(backup_path)
    os.remove(os.path.join(state_dir, MANIFEST))
    backup_dir = os.path.join(state_dir, 'backup')
    if os.path.isdir(backup_dir) and not os.listdir(backup_dir):
        os.rmdir(backup_dir)
    out('Restored the original modules file and removed the hook. Nothing else was changed.')
    return 0


def run(args, out, writable):
    if args.apply and args.undo:
        out('Choose one: --apply or --undo.')
        return 2
    if args.undo:
        return undo(args, out, writable)
    if not os.path.isfile(args.options_file):
        out('No netconsole options file at ' + args.options_file + ': the node is left alone and nothing was changed.')
        return 1
    options_text = read_bytes(args.options_file).decode('utf-8', 'replace')
    port = parse_netconsole_device(options_text)
    if port is None:
        out('No netconsole options in ' + args.options_file + ': the node is left alone and nothing was changed.')
        return 1
    if not PORT_RE.match(port):
        out('The port name in ' + args.options_file + ' is not a plain interface name: the node is left alone and nothing was changed.')
        return 1
    module_name = find_module_file(args.modules_dir)
    hook_path = os.path.join(args.dispatcher_dir, HOOK_NAME)
    hook_data = build_hook(port)
    hook_needed = not (os.path.isfile(hook_path) and read_bytes(hook_path) == hook_data)
    if module_name is None and not hook_needed:
        out('Nothing to change: netconsole is not in the early module list and the hook is in place.')
        return 0
    out('Planned changes:')
    if module_name:
        backup_path = os.path.join(args.state_dir, 'backup', module_name)
        out('  1. Remove the netconsole line from ' + os.path.join(args.modules_dir, module_name) + '. The file as it is now is kept at ' + backup_path + '.')
    if hook_needed:
        out('  2. Install the hook ' + hook_path + ': it runs modprobe netconsole only on the up event of the port ' + port + '.')
    out('  Note: ' + NOTE)
    if not args.apply:
        out('Dry run: nothing was changed. Run again with --apply (needs administrator rights) to make these changes.')
        return 0
    return apply_change(args, out, writable, port, module_name, hook_path, hook_data, hook_needed)


def main(argv=None, out=print, writable=None):
    parser = argparse.ArgumentParser(description='Load netconsole only after the wired port is up. Operator command for a node that already has netconsole set up. Without --apply it only prints the changes.')
    parser.add_argument('--apply', action='store_true', help='make the change (needs administrator rights)')
    parser.add_argument('--undo', action='store_true', help='restore the backed-up modules file and remove the hook')
    parser.add_argument('--modules-dir', default=DEFAULT_MODULES_DIR)
    parser.add_argument('--dispatcher-dir', default=DEFAULT_DISPATCHER_DIR)
    parser.add_argument('--options-file', default=DEFAULT_OPTIONS_FILE)
    parser.add_argument('--state-dir', default=DEFAULT_STATE_DIR)
    args = parser.parse_args(argv)
    try:
        return run(args, out, writable or default_writable)
    except (OSError, ValueError) as exc:
        out('Failed: ' + str(exc) + '. Nothing more was done. A dry run shows the current state; --undo restores the original files if a change was made.')
        return 1


if __name__ == '__main__':
    sys.exit(main())
