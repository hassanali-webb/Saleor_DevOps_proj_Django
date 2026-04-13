import os
import subprocess
import sys
import shutil

def run_command(command, shell=True, check=True):
    print(f">> Running: {command}")
    return subprocess.run(command, shell=shell, check=check)

def main():
    # 1. Env check
    if not os.path.exists(".env"):
        print(">> .env file not found. Creating from .env.example...")
        shutil.copy(".env.example", ".env")

    # 2. Infra setup (Docker)
    print("\n--- [1/3] Starting Infrastructure (Docker) ---")
    try:
        # Check if docker is running
        subprocess.run("docker ps", shell=True, check=True, capture_output=True)
        run_command("docker compose -f .devcontainer/docker-compose.yml up -d db dashboard cache mailpit")
    except subprocess.CalledProcessError:
        print("!! Docker is not running or not found. Skipping infrastructure setup.")
        print("!! Please ensure PostgreSQL and Redis are running manually if you are not using Docker.")
    except Exception as e:
        print(f"!! Error starting Docker: {e}")

    # 3. Migrations
    print("\n--- [2/3] Running Database Migrations ---")
    try:
        run_command("uv run poe migrate")
    except subprocess.CalledProcessError:
        print("!! Migrations failed. Continuing anyway, but services might crash.")

    # 4. Starting services parallel
    # We use a list of command strings for subprocess.Popen with shell=True
    tasks = {
        "API": "uv run poe start",
        "Worker": "uv run poe worker",
        "Scheduler": "uv run poe scheduler"
    }

    print("\n--- [3/3] Starting Saleor Services ---")
    processes = []
    try:
        for name, cmd in tasks.items():
            print(f">> Starting {name}...")
            # On Windows, we use shell=True to allow the terminal to find 'uv' or 'python' scripts
            proc = subprocess.Popen(cmd, shell=True)
            processes.append(proc)

        print("\n" + "="*50)
        print("  SALEOR IS NOW RUNNING")
        print("  API: http://localhost:8000/graphql/")
        print("  Press Ctrl+C to stop all services.")
        print("="*50 + "\n")
        
        # Wait for processes
        for proc in processes:
            proc.wait()

    except KeyboardInterrupt:
        print("\n\n>> Shutting down services...")
        for proc in processes:
            # Attempt to terminate gracefully
            if sys.platform == "win32":
                # On Windows, taskkill is sometimes cleaner for subprocess chains
                subprocess.run(f"taskkill /F /T /PID {proc.pid}", shell=True, capture_output=True)
            else:
                proc.terminate()
        print(">> All services stopped.")

if __name__ == "__main__":
    main()
