# run.py - Автозапуск Telegram Analytics System
import os
import sys
import subprocess
import time
import signal
import threading
from pathlib import Path

# Кольори для консолі
class Colors:
    BLUE = '\033[94m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def print_header():
    """Print header"""
    print(f"\n{Colors.BLUE}{Colors.BOLD}📊 Telegram Channel Analytics System{Colors.ENDC}")
    print(f"{Colors.BLUE}{'='*50}{Colors.ENDC}")
    print(f"{Colors.GREEN}🚀 Auto-start Flutter app and Python API{Colors.ENDC}\n")

def print_header():
    """Print header"""
    print(f"\n{Colors.BLUE}{Colors.BOLD}Telegram Channel Analytics System{Colors.ENDC}")
    print(f"{Colors.BLUE}{'='*50}{Colors.ENDC}")
    print(f"{Colors.GREEN}Auto-start Flutter app and Python API{Colors.ENDC}\n")

def check_requirements():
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
    print(f"DEBUG: Current directory: {current_dir}")
    
    # Check for existing .exe file
    exe_path = current_dir / 'flutter_app' / 'build' / 'windows' / 'x64' / 'runner' / 'Release' / 'telegram_channel_analytics.exe'
    
    flutter_available = False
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
    
    # Check project structure
    required_dirs = ['python_backend', 'flutter_app']
    
    for dir_name in required_dirs:
        dir_path = current_dir / dir_name
        if not dir_path.exists():
            print(f"{Colors.RED}Directory {dir_name} not found in {current_dir}{Colors.ENDC}")
            print(f"DEBUG: Searched in: {dir_path}")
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
        print(f"DEBUG: Changed to directory: {backend_dir}")
        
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
    exe_path = current_dir / 'flutter_app' / 'build' / 'windows' / 'x64' / 'runner' / 'Release' / 'telegram_channel_analytics.exe'
    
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
        print(f"DEBUG: Changed to directory: {flutter_dir}")
        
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
                               capture_output=True, text=True, timeout=300)
        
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
        self.running = True
        
    def start_api(self):
        """Запускає Flask API"""
        print(f"\n{Colors.YELLOW}🌐 Запуск Flask API сервера...{Colors.ENDC}")
        
        try:
            current_dir = Path.cwd()
            if current_dir.name != 'python_backend':
                backend_dir = current_dir.parent / 'python_backend'
            else:
                backend_dir = current_dir
            
            self.api_process = subprocess.Popen(
                [sys.executable, 'flask_api.py'],
                cwd=backend_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Даємо час API запуститися
            time.sleep(3)
            
            if self.api_process.poll() is None:
                print(f"{Colors.GREEN}✅ API сервер запущено (PID: {self.api_process.pid}){Colors.ENDC}")
                print(f"{Colors.BLUE}📡 API доступне на: http://127.0.0.1:8000{Colors.ENDC}")
                return True
            else:
                stdout, stderr = self.api_process.communicate()
                print(f"{Colors.RED}❌ API сервер не запустився:{Colors.ENDC}")
                print(f"{Colors.RED}STDOUT: {stdout}{Colors.ENDC}")
                print(f"{Colors.RED}STDERR: {stderr}{Colors.ENDC}")
                return False
                
        except Exception as e:
            print(f"{Colors.RED}❌ Помилка запуску API: {e}{Colors.ENDC}")
            return False
    
    def start_flutter(self):
        """Запускає Flutter додаток (.exe файл)"""
        print(f"\n{Colors.YELLOW}📱 Запуск Flutter додатку...{Colors.ENDC}")
        
        try:
            current_dir = Path.cwd()
            if current_dir.name == 'python_backend':
                current_dir = current_dir.parent
            
            exe_path = current_dir / 'flutter_app' / 'build' / 'windows' / 'x64' / 'runner' / 'Release' / 'telegram_channel_analytics.exe'
            
            if not exe_path.exists():
                print(f"{Colors.RED}❌ .exe файл не знайдено: {exe_path}{Colors.ENDC}")
                print(f"{Colors.BLUE}💡 Спробуйте збудувати додаток: cd flutter_app && flutter build windows{Colors.ENDC}")
                return False
            
            # Запускаємо .exe файл
            self.flutter_process = subprocess.Popen(
                [str(exe_path)],
                cwd=exe_path.parent,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            print(f"{Colors.GREEN}✅ Flutter додаток запущено (PID: {self.flutter_process.pid}){Colors.ENDC}")
            print(f"{Colors.BLUE}📱 Вікно додатку має відкритися автоматично{Colors.ENDC}")
            
            return True
            
        except Exception as e:
            print(f"{Colors.RED}❌ Помилка запуску Flutter: {e}{Colors.ENDC}")
            return False
    
    def stop_all(self):
        """Зупиняє всі процеси"""
        self.running = False
        print(f"\n{Colors.YELLOW}🛑 Зупинка всіх процесів...{Colors.ENDC}")
        
        if self.flutter_process:
            try:
                self.flutter_process.terminate()
                self.flutter_process.wait(timeout=5)
                print(f"{Colors.GREEN}✅ Flutter додаток зупинено{Colors.ENDC}")
            except:
                self.flutter_process.kill()
                print(f"{Colors.YELLOW}⚠️ Flutter додаток примусово зупинено{Colors.ENDC}")
        
        if self.api_process:
            try:
                self.api_process.terminate()
                self.api_process.wait(timeout=5)
                print(f"{Colors.GREEN}✅ API сервер зупинено{Colors.ENDC}")
            except:
                self.api_process.kill()
                print(f"{Colors.YELLOW}⚠️ API сервер примусово зупинено{Colors.ENDC}")

def main():
    """Main function"""
    print_header()
    
    # Check system requirements
    requirements_ok, flutter_available = check_requirements()
    if not requirements_ok:
        print(f"\n{Colors.RED}System requirements not met. Fix errors and try again.{Colors.ENDC}")
        return 1
    
    # Setup database
    if not setup_database():
        print(f"\n{Colors.RED}Failed to setup database{Colors.ENDC}")
        return 1
    
    # Prepare Flutter app (only if Flutter available)
    if flutter_available:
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
        
        # Start Flutter (if available)
        if flutter_available:
            if not process_manager.start_flutter():
                print(f"{Colors.YELLOW}Flutter didn't start, but API is running{Colors.ENDC}")
        else:
            print(f"\n{Colors.BLUE}Flutter app unavailable. Only API server started.{Colors.ENDC}")
            print(f"{Colors.BLUE}   To use UI create .exe file:{Colors.ENDC}")
            print(f"   cd flutter_app && flutter build windows")
        
        print(f"\n{Colors.GREEN}{Colors.BOLD}System started!{Colors.ENDC}")
        print(f"{Colors.BLUE}Useful commands:{Colors.ENDC}")
        print(f"   • Ctrl+C - stop system")
        print(f"   • API: http://127.0.0.1:8000/api/status")
        if flutter_available:
            print(f"   • Flutter app: running in separate window")
        
        # Wait
        if process_manager.flutter_process:
            process_manager.flutter_process.wait()
        else:
            # If Flutter not started, wait for Ctrl+C
            print(f"\n{Colors.YELLOW}Press Ctrl+C to stop server{Colors.ENDC}")
            while process_manager.running:
                time.sleep(1)
        
    except KeyboardInterrupt:
        pass
    finally:
        process_manager.stop_all()
        print(f"\n{Colors.GREEN}Goodbye!{Colors.ENDC}")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())