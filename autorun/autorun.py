#!/opt/BotWave/venv/bin/python3
# This path won't be correct if you didn't use the https://botwave.dpip.lol/install installer or similar.

# BotWave Auto-runner
# https://github.com/dpipstudio/botwave
# https://botwave.dpip.lol
# A DPIP Studio project. https://dpip.lol
# Licensed under GPL-v3.0 (see LICENSE)

import os
import sys
import subprocess
import argparse
import platform
from pathlib       import Path
from typing        import Any
from dlogger       import DLogger

# using this to access to the shared dir files
sys.path.append(str(Path(__file__).resolve().parent.parent))

from shared.dirutils import BW_PATH


# Configuration
VENV_PYTHON = str(Path(BW_PATH) / "venv" / "bin" / "python3")
CLIENT_SCRIPT = str(Path(BW_PATH) / "client" / "client.py")
SERVER_SCRIPT = str(Path(BW_PATH) / "server" / "server.py")
LOCAL_SCRIPT = str(Path(BW_PATH) / "local" / "local.py")
SYSTEMD_DIR = "/etc/systemd/system"

Log: Any = DLogger(
    icons={
        'success': 'OK',
        'error': 'ERR',
        'warning': 'WARN',
        'info': 'INFO',
        'service': 'SVC',
        'system': 'SYS',
        'file': 'FILE',
        'install': 'INST',
        'start': 'START',
        'stop': 'STOP',
        'status': 'STAT',
        'uninstall': 'UNINST',
    },
    styles={
        'success': 'bright_green',
        'error': 'bright_red',
        'warning': 'bright_yellow',
        'info': 'bright_cyan',
        'service': 'magenta',
        'system': 'cyan',
        'file': 'yellow',
        'install': 'bright_green',
        'start': 'bright_green',
        'stop': 'bright_red',
        'status': 'bright_cyan',
        'uninstall': 'bright_yellow',
    }
)

class SystemdService:
    def __init__(self, service_name: str, script_path: str, args: list[str]):
        self.service_name = service_name
        self.script_path = script_path
        self.args = args

    def generate_service_file(self):
        args_str = ' '.join(self.args) if self.args else ''
        service_content = f"""[Unit]
Description=BotWave {self.service_name.replace('bw-', '').title()}
After=network.target
Wants=network.target

[Service]
Type=simple
ExecStart={VENV_PYTHON} {self.script_path} {args_str}
Restart=always
RestartSec=5
StandardOutput=journal
StandardError=journal
SyslogIdentifier=botwave-{self.service_name.replace('bw-', '')}
User=root
Group=root
KillSignal=SIGINT

#environment
Environment=PYTHONPATH={BW_PATH}
Environment=PATH={BW_PATH}/venv/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

[Install]
WantedBy=multi-user.target
"""
        return service_content

    def get_service_path(self):
        """Get the full path to the service file"""
        return os.path.join(SYSTEMD_DIR, f"{self.service_name}.service")

    def install(self):
        try:
            service_file_path = self.get_service_path()
            service_content = self.generate_service_file()
            with open(service_file_path, 'w') as f:
                f.write(service_content)
            os.chmod(service_file_path, 0o644)
            subprocess.run(['systemctl', 'daemon-reload'], check=True)
            subprocess.run(['systemctl', 'enable', self.service_name], check=True)
            Log.install(f"Service {self.service_name} installed and enabled")
            return True
        except subprocess.CalledProcessError as e:
            Log.error(f"Error installing service {self.service_name}: {e}")
            return False
        except Exception as e:
            Log.error(f"Error creating service file for {self.service_name}: {e}")
            return False

    def uninstall(self):
        try:
            subprocess.run(['systemctl', 'stop', self.service_name],
                         stderr=subprocess.DEVNULL)
            subprocess.run(['systemctl', 'disable', self.service_name],
                         stderr=subprocess.DEVNULL)
            service_file_path = self.get_service_path()
            if os.path.exists(service_file_path):
                os.remove(service_file_path)
            subprocess.run(['systemctl', 'daemon-reload'], check=True)
            Log.uninstall(f"Service {self.service_name} uninstalled")
            return True
        except Exception as e:
            Log.error(f"Error uninstalling service {self.service_name}: {e}")
            return False

    def start(self):
        try:
            subprocess.run(['systemctl', 'start', self.service_name], check=True)
            Log.start(f"Service {self.service_name} started")
            return True
        except subprocess.CalledProcessError as e:
            Log.error(f"Error starting service {self.service_name}: {e}")
            return False

    def stop(self):
        try:
            subprocess.run(['systemctl', 'stop', self.service_name], check=True)
            Log.stop(f"Service {self.service_name} stopped")
            return True
        except subprocess.CalledProcessError as e:
            Log.error(f"Error stopping service {self.service_name}: {e}")
            return False

    def status(self):
        try:
            result = subprocess.run(['systemctl', 'is-active', self.service_name],
                                  capture_output=True, text=True)
            status = result.stdout.strip()
            Log.status(f"Service {self.service_name}: {status}")
            if status == 'active':
                subprocess.run(['journalctl', '-u', self.service_name, '--lines=10', '--no-pager'])
            return status == 'active'
        except subprocess.CalledProcessError:
            Log.status(f"Service {self.service_name}: not found")
            return False

def check_system_requirements():
    errors: list[str] = []
    if platform.system() not in ['Linux', 'Darwin']:
        errors.append("This script requires a Unix-like system (Linux/macOS)")

    if not os.path.exists('/bin/systemctl') and not os.path.exists('/usr/bin/systemctl'):
        errors.append("systemd is required but not found")

    if os.geteuid() != 0:
        errors.append("This script must be run as root (use sudo)")

    if not os.path.exists(BW_PATH):
        errors.append(f"BotWave directory not found: {BW_PATH}")

    if not os.path.exists(VENV_PYTHON):
        errors.append(f"Python virtual environment not found: {VENV_PYTHON}")

    if errors:
        Log.error("System requirements check failed:")
        for error in errors:
            Log.error(f"  - {error}")

        return False
    
    Log.success("System requirements check passed")
    return True

def check_script_exists(script_path: str, script_type: str):
    if not os.path.exists(script_path):
        Log.error(f"{script_type} script not found: {script_path}")
        return False
    
    if not os.access(script_path, os.R_OK):
        Log.error(f"{script_type} script is not readable: {script_path}")
        return False
    
    Log.success(f"{script_type} script found: {script_path}")
    return True

def create_directories():
    directories = [
        f"{BW_PATH}/uploads",
        f"{BW_PATH}/handlers"
    ]
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        Log.file(f"Directory ensured: {directory}")

def main():
    Log.header("BotWave Autorun - Systemd Service Manager")
    parser = argparse.ArgumentParser(
        description='BotWave Autorun - Systemd Service Manager',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  sudo bw-autorun client 192.168.1.100 --port 9938 --pk mypasskey
  sudo bw-autorun server --pk mypasskey
  sudo bw-autorun local
Service Management:
  sudo bw-autorun --start client
  sudo bw-autorun --stop server
  sudo bw-autorun --status local
  sudo bw-autorun --uninstall client
        """
    )
    parser.add_argument('mode', nargs='?', choices=['client', 'server', 'local'],
                       help='Service type to manage')
    parser.add_argument('args', nargs=argparse.REMAINDER, help='Arguments to pass to the service')
    parser.add_argument('--start', action='store_true', help='Start service(s)')
    parser.add_argument('--stop', action='store_true', help='Stop service(s)')
    parser.add_argument('--restart', action='store_true', help='Restart service(s)')
    parser.add_argument('--status', action='store_true', help='Show service status')
    parser.add_argument('--uninstall', action='store_true', help='Uninstall service(s)')

    args = parser.parse_args()

    if not check_system_requirements():
        sys.exit(1)

    create_directories()

    if args.start or args.stop or args.restart or args.status or args.uninstall:
        if not args.mode:
            Log.error("Mode (client/server/local) required for service management")
            sys.exit(1)

        services: list[SystemdService] = []
        if args.mode == 'client':
            services.append(SystemdService('bw-client', CLIENT_SCRIPT, ['--skip-checks']))

        if args.mode == 'server':
            services.append(SystemdService('bw-server', SERVER_SCRIPT, ['--daemon', '--skip-checks']))

        if args.mode == 'local':
            services.append(SystemdService('bw-local', LOCAL_SCRIPT, ['--daemon', '--skip-checks']))

        for service in services:
            if args.start:
                service.start()

            elif args.stop:
                service.stop()

            elif args.restart:
                service.stop()
                service.start()

            elif args.status:
                service.status()

            elif args.uninstall:
                service.uninstall()

        sys.exit(0)

    if not args.mode:
        parser.print_help()
        sys.exit(1)

    success = True

    if args.mode == 'client':
        if not check_script_exists(CLIENT_SCRIPT, 'Client'):
            success = False
        else:
            Log.info("Installing BotWave Client service...")
            client_args = args.args.copy()
            if '--skip-checks' not in client_args:
                client_args.append('--skip-checks')
            client_service = SystemdService('bw-client', CLIENT_SCRIPT, client_args)
            if client_service.install():
                client_service.start()
            else:
                success = False

    if args.mode == 'server':
        if not check_script_exists(SERVER_SCRIPT, 'Server'):
            success = False
        else:
            Log.info("Installing BotWave Server service...")
            server_args = args.args.copy()
            if '--daemon' not in server_args:
                server_args.append('--daemon')

            if '--skip-checks' not in server_args:
                server_args.append('--skip-checks')

            server_service = SystemdService('bw-server', SERVER_SCRIPT, server_args)
            if server_service.install():
                server_service.start()
            else:
                success = False

    if args.mode == 'local':
        if not check_script_exists(LOCAL_SCRIPT, 'Local'):
            success = False
        else:
            Log.info("Installing BotWave Local service...")
            local_args = args.args.copy()
            if '--daemon' not in local_args:
                local_args.append('--daemon')

            if '--skip-checks' not in local_args:
                local_args.append('--skip-checks')

            local_service = SystemdService('bw-local', LOCAL_SCRIPT, local_args)
            if local_service.install():
                local_service.start()
            else:
                success = False

    if success:
        Log.success(f"BotWave {args.mode} service installed and started successfully!")
        Log.info("Service Management Commands:")
        Log.info(f"  sudo systemctl status bw-{args.mode}  # Check {args.mode} status")
        Log.info(f"  sudo systemctl start bw-{args.mode}  # Start {args.mode}")
        Log.info(f"  sudo systemctl stop bw-{args.mode}  # Stop {args.mode}")
        Log.info(f"  sudo journalctl -u bw-{args.mode} -f  # View {args.mode} logs")
    else:
        Log.error(f"Failed to install BotWave {args.mode} service(s)")
        sys.exit(1)

if __name__ == "__main__":
    main()