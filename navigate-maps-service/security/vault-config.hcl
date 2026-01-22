# HashiCorp Vault Configuration
# Secrets Management for Navigate Maps

storage "file" {
  path = "/vault/data"
}

listener "tcp" {
  address     = "0.0.0.0:8200"
  tls_disable = 0
  tls_cert_file = "/vault/certs/cert.pem"
  tls_key_file  = "/vault/certs/key.pem"
}

api_addr = "https://vault.yourdomain.com:8200"
cluster_addr = "https://vault.yourdomain.com:8201"
ui = true

# Enable audit logging
audit {
  file {
    file_path = "/vault/logs/audit.log"
  }
}

# Seal configuration (auto-unseal with cloud KMS recommended for production)
seal "gcpckms" {
  project     = "your-gcp-project"
  region      = "asia-south1"
  key_ring    = "vault-keyring"
  crypto_key  = "vault-key"
}
