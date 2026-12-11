import os
import sys
import subprocess
import webbrowser
import time

def main():
    root_dir = os.path.dirname(os.path.abspath(__file__))
    backend_dir = os.path.join(root_dir, "backend")
    frontend_dir = os.path.join(root_dir, "frontend")
    dist_dir = os.path.join(frontend_dir, "dist")

    print("=" * 60)
    print("      Démarrage de l'Application Web Full-Stack Pre2Y       ")
    print("=" * 60)

    # Check if frontend is built
    if not os.path.exists(dist_dir) or not os.path.exists(os.path.join(dist_dir, "index.html")):
        print("\n[1/2] Compilation du bundle de production React...")
        subprocess.run("npm run build", shell=True, cwd=frontend_dir, check=True)
        print("      Compilation du frontend terminée avec succès !")
    else:
        print("\n[1/2] Bundle frontend de production prêt.")

    print("\n[2/2] Lancement du serveur Pre2Y sur http://127.0.0.1:8000 ...")
    print("      Documentation de l'API : http://127.0.0.1:8000/docs")
    print("      Appuyez sur Ctrl+C pour arrêter l'application.")
    print("=" * 60 + "\n")

    sys.path.insert(0, backend_dir)
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False, app_dir=backend_dir)

if __name__ == "__main__":
    main()
