# run.py - Auto-start Telegram Analytics System (Fixed)
import os
import sys
import io
import subprocess
import time
import signal
import threading
import shutil
import json
import socket
import urllib.request
from pathlib import Path

# Fix encoding issues on Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Colors for console
class Colors:
    BLUE = '\033[94m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'


def env_bool(name, default=False):
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in ('1', 'true', 'yes', 'on')


def get_local_ip():
    """Best-effort LAN IP detection for cross-device Flutter runs."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.connect(("8.8.8.8", 80))
            return sock.getsockname()[0]
        finally:
            sock.close()
    except OSError:
        return None


def build_utf8_env():
    """Ensure spawned Python subprocesses keep UTF-8 output on Windows."""
    env = os.environ.copy()
    env['PYTHONIOENCODING'] = 'utf-8'
    env['PYTHONLEGACYWINDOWSSTDIO'] = '1'
    return env

def print_header():
    """Print header"""
    print(f"\n{Colors.BLUE}{Colors.BOLD}Telegram Channel Analytics System{Colors.ENDC}")
    print(f"{Colors.BLUE}{'='*50}{Colors.ENDC}")
    print(f"{Colors.GREEN}Auto-start Flutter app and Python API{Colors.ENDC}\n")

def check_requirements(need_flutter=True):
    """Check system requirements"""
    print(f"{Colors.YELLOW}Checking system requirements...{Colors.ENDC}")
    
    # Check Python version
    try:
        python_version = sys.version_info
        if python_version.major < 3 or python_version.minor < 8:
            print(f"{Colors.RED}Python 3.8+ required, found {python_version.major}.{python_version.minor}{Colors.ENDC}")
            return False, False
        print(f"{Colors.GREEN}Python {python_version.major}.{python_version.minor}.{python_version.micro}{Colors.ENDC}")
    except Exception as e:
        print(f"{Colors.RED}Python check error: {e}{Colors.ENDC}")
        return False, False
    
    # Determine current directory
    current_dir = Path.cwd()
    print(f"Current directory: {current_dir}")
    
    flutter_available = False
    if need_flutter:
        exe_path = current_dir / 'flutter_app' / 'build' / 'windows' / 'x64' / 'runner' / 'Release' / 'flutter_application_1.exe'

        if exe_path.exists():
            print(f"{Colors.GREEN}Flutter .exe file found{Colors.ENDC}")
            flutter_available = True
        else:
            # Check Flutter for building
            try:
                result = subprocess.run(['flutter', '--version'],
                                      capture_output=True, text=True, timeout=10)
                if result.returncode == 0:
                    flutter_version = result.stdout.split('\n')[0]
                    print(f"{Colors.GREEN}{flutter_version}{Colors.ENDC}")
                    print(f"{Colors.YELLOW}.exe file not found, will be created automatically{Colors.ENDC}")
                    flutter_available = True
                else:
                    print(f"{Colors.YELLOW}Flutter app not ready{Colors.ENDC}")
                    print(f"{Colors.BLUE}To create .exe file run:{Colors.ENDC}")
                    print(f"   cd flutter_app && flutter build windows")
                    flutter_available = False
            except FileNotFoundError:
                print(f"{Colors.YELLOW}Flutter not installed{Colors.ENDC}")
                print(f"{Colors.BLUE}To create .exe file:{Colors.ENDC}")
                print(f"   1. Install Flutter: https://flutter.dev/docs/get-started/install")
                print(f"   2. Run: cd flutter_app && flutter build windows")
                flutter_available = False
            except Exception as e:
                print(f"{Colors.YELLOW}Flutter check error: {e}{Colors.ENDC}")
                flutter_available = False
    else:
        print(f"{Colors.BLUE}Backend-only mode: Flutter desktop launch skipped{Colors.ENDC}")
    
    # Check project structure
    required_dirs = ['python_backend']
    if need_flutter:
        required_dirs.append('flutter_app')
    
    for dir_name in required_dirs:
        dir_path = current_dir / dir_name
        if not dir_path.exists():
            print(f"{Colors.RED}Directory {dir_name} not found in {current_dir}{Colors.ENDC}")
            return False, False
        else:
            print(f"{Colors.GREEN}Found directory {dir_name}{Colors.ENDC}")
    
    print(f"{Colors.GREEN}Project structure OK{Colors.ENDC}")
    return True, flutter_available

def setup_database():
    """Setup database"""
    print(f"\n{Colors.YELLOW}Setting up database...{Colors.ENDC}")
    
    try:
        # Determine backend directory
        current_dir = Path.cwd()
        backend_dir = current_dir / 'python_backend'
        
        if not backend_dir.exists():
            print(f"{Colors.RED}python_backend directory not found{Colors.ENDC}")
            return False
        
        os.chdir(backend_dir)
        
        # Run migration
        result = subprocess.run([sys.executable, 'database_migration.py'], 
                               capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            print(f"{Colors.GREEN}Database ready{Colors.ENDC}")
            return True
        else:
            print(f"{Colors.RED}Database setup error: {result.stderr}{Colors.ENDC}")
            return False
            
    except Exception as e:
        print(f"{Colors.RED}Database setup error: {e}{Colors.ENDC}")
        return False
    finally:
        # Return to root directory
        os.chdir(current_dir)

def install_flutter_deps():
    """Install Flutter dependencies and build .exe if needed"""
    print(f"\n{Colors.YELLOW}Preparing Flutter app...{Colors.ENDC}")
    
    current_dir = Path.cwd()
    exe_path = current_dir / 'flutter_app' / 'build' / 'windows' / 'x64' / 'runner' / 'Release' / 'flutter_application_1.exe'
    
    # If .exe already exists, do nothing
    if exe_path.exists():
        print(f"{Colors.GREEN}.exe file already ready{Colors.ENDC}")
        return True
    
    try:
        flutter_dir = current_dir / 'flutter_app'
        
        if not flutter_dir.exists():
            print(f"{Colors.RED}flutter_app directory not found{Colors.ENDC}")
            return False
        
        os.chdir(flutter_dir)
        
        # Install dependencies
        print(f"{Colors.YELLOW}Installing dependencies...{Colors.ENDC}")
        result = subprocess.run(['flutter', 'pub', 'get'], 
                               capture_output=True, text=True, timeout=60)
        
        if result.returncode != 0:
            print(f"{Colors.RED}Dependencies installation error: {result.stderr}{Colors.ENDC}")
            return False
        
        print(f"{Colors.GREEN}Dependencies installed{Colors.ENDC}")
        
        # Build .exe file
        print(f"{Colors.YELLOW}Building .exe file (this may take several minutes)...{Colors.ENDC}")
        result = subprocess.run(['flutter', 'build', 'windows'], 
                               capture_output=True, text=True, timeout=600)
        
        if result.returncode == 0:
            print(f"{Colors.GREEN}.exe file created{Colors.ENDC}")
            return True
        else:
            print(f"{Colors.RED}.exe build error: {result.stderr}{Colors.ENDC}")
            return False
            
    except Exception as e:
        print(f"{Colors.RED}Flutter preparation error: {e}{Colors.ENDC}")
        return False
    finally:
        # Return to root directory
        os.chdir(current_dir)

class ProcessManager:
    def __init__(self):
        self.api_process = None
        self.flutter_process = None
        self.monitoring_process = None
        self.ngrok_process = None
        self.ngrok_url = None
        self.api_urls = []
        self.running = True
        
    def start_api(self):
        """Start Flask API with real-time output"""
        print(f"\n{Colors.YELLOW}Starting Flask API server...{Colors.ENDC}")
        
        try:
            current_dir = Path.cwd()
            backend_dir = current_dir / 'python_backend'
            flask_file = backend_dir / 'flask_api.py'
            
            # Check if files exist
            if not backend_dir.exists():
                print(f"{Colors.RED}Backend directory not found: {backend_dir}{Colors.ENDC}")
                return False
                
            if not flask_file.exists():
                print(f"{Colors.RED}flask_api.py not found: {flask_file}{Colors.ENDC}")
                return False
            
            # Set UTF-8 environment
            env = build_utf8_env()
            api_host = env.get('FLASK_HOST', '127.0.0.1')
            api_port = env.get('FLASK_PORT', '8000')
            
            # Запуск з real-time виводом в консоль (БЕЗ subprocess.PIPE!)
            self.api_process = subprocess.Popen(
                [sys.executable, 'flask_api.py'],
                cwd=str(backend_dir),
                env=env
            )
            
            # Give API time to start
            time.sleep(2)
            
            if self.api_process.poll() is None:
                self.api_urls = [f"http://127.0.0.1:{api_port}/api/status"]
                if api_host == '0.0.0.0':
                    local_ip = get_local_ip()
                    if local_ip:
                        self.api_urls.append(f"http://{local_ip}:{api_port}/api/status")
                print(f"{Colors.GREEN}API server started (PID: {self.api_process.pid}){Colors.ENDC}")
                print(f"{Colors.BLUE}API available at: http://127.0.0.1:{api_port}{Colors.ENDC}")
                if len(self.api_urls) > 1:
                    print(f"{Colors.BLUE}LAN API URL: {self.api_urls[1].replace('/api/status', '/api')}{Colors.ENDC}")
                print(f"{Colors.YELLOW}Flask output will appear below:{Colors.ENDC}")
                print("-" * 50)
                return True
            else:
                print(f"{Colors.RED}API server failed to start immediately{Colors.ENDC}")
                return False
                
        except Exception as e:
            print(f"{Colors.RED}API start error: {e}{Colors.ENDC}")
            return False
    
    def start_monitoring(self):
        """Start monitoring process"""
        print(f"\n{Colors.YELLOW}Starting monitoring...{Colors.ENDC}")
        try:
            project_dir = Path(__file__).resolve().parent
            backend_dir = project_dir / 'python_backend'
            parser_file = backend_dir / 'admin_log_parser.py'
            userbot_file = backend_dir / 'telegram_userbot.py'
            env = build_utf8_env()

            if not backend_dir.exists():
                print(f"{Colors.RED}Backend directory not found: {backend_dir}{Colors.ENDC}")
                return False

            if not userbot_file.exists():
                print(f"{Colors.RED}telegram_userbot.py not found: {userbot_file}{Colors.ENDC}")
                return False

            # First, run one-shot admin log sync (absolute path, independent from current cwd)
            if parser_file.exists():
                print(f"{Colors.YELLOW}Running admin log sync...{Colors.ENDC}")
                sync_result = subprocess.run(
                    [
                        sys.executable,
                        str(parser_file),
                        'full',
                        '--hours',
                        '168',
                        '--page-limit',
                        '100',
                    ],
                    cwd=str(backend_dir),
                    env=env,
                )
                if sync_result.returncode == 0:
                    print(f"{Colors.GREEN}Admin log sync completed{Colors.ENDC}")
                else:
                    print(f"{Colors.YELLOW}Admin log sync finished with code {sync_result.returncode}{Colors.ENDC}")
            else:
                print(f"{Colors.YELLOW}admin_log_parser.py not found, skipping sync{Colors.ENDC}")

            # Then start real-time userbot monitoring
            self.monitoring_process = subprocess.Popen(
                [sys.executable, str(userbot_file)],
                cwd=str(backend_dir),
                env=env,
            )
            time.sleep(2)
            
            if self.monitoring_process.poll() is None:
                print(f"{Colors.GREEN}Monitoring started (PID: {self.monitoring_process.pid}){Colors.ENDC}")
                print(f"{Colors.YELLOW}Userbot output will appear below:{Colors.ENDC}")
                return True
            else:
                print(f"{Colors.RED}Monitoring failed to start{Colors.ENDC}")
                return False
        except Exception as e:
            print(f"{Colors.RED}Monitoring error: {e}{Colors.ENDC}")
            return False

    def _get_ngrok_public_url(self, timeout_seconds=10):
        api_url = "http://127.0.0.1:4040/api/tunnels"
        deadline = time.time() + timeout_seconds
        while time.time() < deadline:
            try:
                with urllib.request.urlopen(api_url, timeout=2) as response:
                    data = json.loads(response.read().decode("utf-8"))
                for tunnel in data.get("tunnels", []):
                    public_url = tunnel.get("public_url")
                    proto = tunnel.get("proto")
                    if public_url and proto in ("https", "http"):
                        return public_url
            except Exception:
                pass
            time.sleep(0.5)
        return None

    def start_ngrok(self, port=8000):
        """Start ngrok tunnel for API"""
        print(f"\n{Colors.YELLOW}Starting ngrok tunnel...{Colors.ENDC}")

        if shutil.which("ngrok") is None:
            print(f"{Colors.YELLOW}ngrok not found in PATH. Install ngrok or add it to PATH to enable tunnel.{Colors.ENDC}")
            return False

        try:
            self.ngrok_process = subprocess.Popen(
                [
                    "ngrok",
                    "http",
                    f"--domain=lophophoral-billye-overhastily.ngrok-free.dev",
                    str(port),
                    "--log=stdout",
                ]
            )

            time.sleep(1)
            if self.ngrok_process.poll() is not None:
                print(f"{Colors.RED}ngrok failed to start. Check ngrok configuration or auth token.{Colors.ENDC}")
                return False

            self.ngrok_url = self._get_ngrok_public_url()
            if self.ngrok_url:
                print(f"{Colors.GREEN}ngrok tunnel started{Colors.ENDC}")
                print(f"{Colors.BLUE}Public URL: {self.ngrok_url}{Colors.ENDC}")
            else:
                print(f"{Colors.YELLOW}ngrok started, but public URL not found yet.{Colors.ENDC}")
                print(f"{Colors.BLUE}Check ngrok status at: http://127.0.0.1:4040{Colors.ENDC}")
            print(f"{Colors.YELLOW}ngrok output will appear below:{Colors.ENDC}")
            print("-" * 50)

            return True
        except Exception as e:
            print(f"{Colors.RED}ngrok start error: {e}{Colors.ENDC}")
            return False
    
    def start_flutter(self):
        """Start Flutter app (.exe file)"""
        print(f"\n{Colors.YELLOW}Starting Flutter app...{Colors.ENDC}")
        
        try:
            current_dir = Path.cwd()
            if current_dir.name == 'python_backend':
                current_dir = current_dir.parent
            
            exe_path = current_dir / 'flutter_app' / 'build' / 'windows' / 'x64' / 'runner' / 'Release' / 'flutter_application_1.exe'
            
            if not exe_path.exists():
                print(f"{Colors.RED}.exe file not found: {exe_path}{Colors.ENDC}")
                print(f"{Colors.BLUE}Try building the app: cd flutter_app && flutter build windows{Colors.ENDC}")
                return False
            
            # Start .exe file
            self.flutter_process = subprocess.Popen(
                [str(exe_path)],
                cwd=exe_path.parent
            )
            
            print(f"{Colors.GREEN}Flutter app started (PID: {self.flutter_process.pid}){Colors.ENDC}")
            print(f"{Colors.BLUE}App window should open automatically{Colors.ENDC}")
            
            return True
            
        except Exception as e:
            print(f"{Colors.RED}Flutter start error: {e}{Colors.ENDC}")
            return False
    
    def stop_all(self):
        """Stop all processes"""
        self.running = False
        print(f"\n{Colors.YELLOW}Stopping all processes...{Colors.ENDC}")
        
        if self.flutter_process:
            try:
                self.flutter_process.terminate()
                self.flutter_process.wait(timeout=5)
                print(f"{Colors.GREEN}Flutter app stopped{Colors.ENDC}")
            except:
                self.flutter_process.kill()
                print(f"{Colors.YELLOW}Flutter app force stopped{Colors.ENDC}")
        
        if self.api_process:
            try:
                self.api_process.terminate()
                self.api_process.wait(timeout=5)
                print(f"{Colors.GREEN}API server stopped{Colors.ENDC}")
            except:
                self.api_process.kill()
                print(f"{Colors.YELLOW}API server force stopped{Colors.ENDC}")
        
        if self.monitoring_process:
            try:
                self.monitoring_process.terminate()
                self.monitoring_process.wait(timeout=5)
                print(f"{Colors.GREEN}Monitoring stopped{Colors.ENDC}")
            except:
                self.monitoring_process.kill()
                print(f"{Colors.YELLOW}Monitoring force stopped{Colors.ENDC}")

        if self.ngrok_process:
            try:
                self.ngrok_process.terminate()
                self.ngrok_process.wait(timeout=5)
                print(f"{Colors.GREEN}ngrok stopped{Colors.ENDC}")
            except:
                self.ngrok_process.kill()
                print(f"{Colors.YELLOW}ngrok force stopped{Colors.ENDC}")

def main():
    """Main function"""
    print_header()
    backend_only = '--backend-only' in sys.argv or env_bool('RUN_BACKEND_ONLY')
    enable_ngrok = env_bool('ENABLE_NGROK', not backend_only)
    
    # Check system requirements
    requirements_ok, flutter_available = check_requirements(need_flutter=not backend_only)
    if not requirements_ok:
        print(f"\n{Colors.RED}System requirements not met. Fix errors and try again.{Colors.ENDC}")
        return 1
    
    # Setup database
    if not setup_database():
        print(f"\n{Colors.RED}Failed to setup database{Colors.ENDC}")
        return 1
    
    # Prepare Flutter app (only if Flutter available)
    if flutter_available and not backend_only:
        if not install_flutter_deps():
            print(f"\n{Colors.YELLOW}Failed to prepare Flutter app{Colors.ENDC}")
            print(f"{Colors.BLUE}API server will still be started{Colors.ENDC}")
            flutter_available = False
    
    # Create process manager
    process_manager = ProcessManager()
    
    # Signal handler for graceful shutdown
    def signal_handler(signum, frame):
        print(f"\n{Colors.YELLOW}Received shutdown signal...{Colors.ENDC}")
        process_manager.stop_all()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # Start API
        if not process_manager.start_api():
            return 1

        # Start ngrok tunnel for API
        if enable_ngrok:
            if not process_manager.start_ngrok(port=8000):
                print(f"{Colors.YELLOW}ngrok tunnel didn't start, API will remain local-only{Colors.ENDC}")
        else:
            print(f"{Colors.BLUE}ngrok skipped{Colors.ENDC}")

        # Start Telegram monitoring
        if not process_manager.start_monitoring():
            print(f"{Colors.YELLOW}Monitoring didn't start, API will continue without live Telegram sync{Colors.ENDC}")
        
        # Start Flutter (if available)
        if flutter_available and not backend_only:
            if not process_manager.start_flutter():
                print(f"{Colors.YELLOW}Flutter didn't start, but API is running{Colors.ENDC}")
        elif backend_only:
            print(f"\n{Colors.BLUE}Backend-only mode enabled. Flutter desktop app was not started.{Colors.ENDC}")
        else:
            print(f"\n{Colors.BLUE}Flutter app unavailable. Only API server started.{Colors.ENDC}")
            print(f"{Colors.BLUE}To use UI create .exe file: cd flutter_app && flutter build windows{Colors.ENDC}")
        
        print(f"\n{Colors.GREEN}{Colors.BOLD}System started!{Colors.ENDC}")
        print(f"{Colors.BLUE}Available services:{Colors.ENDC}")
        print(f"  • API: http://127.0.0.1:8000/api/status")
        if process_manager.ngrok_url:
            print(f"  • ngrok: {process_manager.ngrok_url}")
        elif process_manager.ngrok_process:
            print(f"  • ngrok: running (check http://127.0.0.1:4040)")
        print(f"  • Telegram monitoring: {'running' if process_manager.monitoring_process else 'not running'}")
        print(f"  • Press Ctrl+C to stop system")
        if flutter_available:
            print(f"  • Flutter app: running in separate window")
        print()
        
        # Wait
        if process_manager.flutter_process:
            try:
                process_manager.flutter_process.wait()
            except KeyboardInterrupt:
                pass
        else:
            # If Flutter not started, wait for Ctrl+C
            print(f"{Colors.YELLOW}Press Ctrl+C to stop server{Colors.ENDC}")
            try:
                while process_manager.running:
                    time.sleep(1)
            except KeyboardInterrupt:
                pass
        
    except KeyboardInterrupt:
        pass
    except Exception as e:
        print(f"{Colors.RED}Unexpected error: {e}{Colors.ENDC}")
    finally:
        process_manager.stop_all()
        print(f"\n{Colors.GREEN}Goodbye!{Colors.ENDC}")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
