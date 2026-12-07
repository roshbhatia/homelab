import sys
import bcrypt

if len(sys.argv) != 2:
    print("Usage: argocd-bcrypt.py <password>", file=sys.stderr)
    sys.exit(1)

password = sys.argv[1]
salt = bcrypt.gensalt(rounds=10)
hashed = bcrypt.hashpw(password.encode(), salt).decode()
print(hashed)
