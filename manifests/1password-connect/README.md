# 1Password Secrets Setup

Before deploying the 1Password Connect and Secrets Operator, you must create the following secrets manually in the `1password` namespace.

## 1. Create the `1password` namespace

```bash
kubectl create namespace 1password
```

## 2. Create the `op-credentials` secret

This secret contains the `1password-credentials.json` file generated from 1Password.

```bash
kubectl create secret generic op-credentials 
  --namespace 1password 
  --from-file=1password-credentials.json=<path/to/your/1password-credentials.json>
```

## 3. Create the `onepassword-token` secret

This secret contains the Connect token.

```bash
kubectl create secret generic onepassword-token 
  --namespace 1password 
  --from-literal=token=<your-connect-token>
```
