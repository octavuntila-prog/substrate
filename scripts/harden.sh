#!/bin/bash
# ══════════════════════════════════════════════════════
# SUBSTRATE — Server Hardening Script
# Run on: 89.167.44.29 (v1+v2) and 77.42.39.175 (Sentinel)
# ══════════════════════════════════════════════════════
# 
# WHAT THIS DOES:
# 1. SSH: Disable password auth, root password login
# 2. Firewall: Only allow 22, 80, 443
# 3. Fail2ban: Block brute force attempts
# 4. Auto-updates: Security patches only
# 5. Swap: Add 2GB swap for stability
#
# BEFORE RUNNING:
# - Make sure you have SSH key access (not just password)
# - Test: ssh -i ~/.ssh/your_key root@server
# - If you only have password access, add your key FIRST:
#   ssh-copy-id -i ~/.ssh/your_key root@server
#
# USAGE:
#   chmod +x harden.sh
#   ./harden.sh
# ══════════════════════════════════════════════════════

set -e

echo "╔═══════════════════════════════════════════════════╗"
echo "║  SUBSTRATE — Server Hardening                     ║"
echo "╚═══════════════════════════════════════════════════╝"

# ── 1. SSH Hardening ──
echo ""
echo "── Step 1: SSH Hardening ──"

# Check if SSH key is available before locking out password
if [ ! -f /root/.ssh/authorized_keys ] || [ ! -s /root/.ssh/authorized_keys ]; then
    echo "⚠️  ERROR: No SSH keys found in /root/.ssh/authorized_keys"
    echo "   Add your SSH key first: ssh-copy-id root@this-server"
    echo "   Skipping SSH hardening to avoid lockout."
else
    # Backup
    cp /etc/ssh/sshd_config /etc/ssh/sshd_config.backup.$(date +%Y%m%d)

    # Disable password authentication
    sed -i 's/^#*PasswordAuthentication.*/PasswordAuthentication no/' /etc/ssh/sshd_config
    sed -i 's/^#*PermitRootLogin.*/PermitRootLogin prohibit-password/' /etc/ssh/sshd_config
    sed -i 's/^#*ChallengeResponseAuthentication.*/ChallengeResponseAuthentication no/' /etc/ssh/sshd_config
    
    # Disable empty passwords
    sed -i 's/^#*PermitEmptyPasswords.*/PermitEmptyPasswords no/' /etc/ssh/sshd_config
    
    # Limit auth attempts
    sed -i 's/^#*MaxAuthTries.*/MaxAuthTries 3/' /etc/ssh/sshd_config
    
    systemctl restart sshd
    echo "✓ SSH: password auth disabled, key-only access"
fi

# ── 2. Firewall (UFW) ──
echo ""
echo "── Step 2: Firewall ──"

apt-get update -qq
apt-get install -y -qq ufw > /dev/null 2>&1

# Reset and configure
ufw --force reset > /dev/null 2>&1
ufw default deny incoming
ufw default allow outgoing
ufw allow 22/tcp    # SSH
ufw allow 80/tcp    # HTTP (Caddy redirect)
ufw allow 443/tcp   # HTTPS
ufw --force enable
echo "✓ Firewall: only SSH (22), HTTP (80), HTTPS (443)"

# ── 3. Fail2ban ──
echo ""
echo "── Step 3: Fail2ban ──"

apt-get install -y -qq fail2ban > /dev/null 2>&1

cat > /etc/fail2ban/jail.local << 'EOF'
[DEFAULT]
bantime = 3600
findtime = 600
maxretry = 5

[sshd]
enabled = true
port = ssh
filter = sshd
logpath = /var/log/auth.log
maxretry = 3
bantime = 86400
EOF

systemctl enable fail2ban > /dev/null 2>&1
systemctl restart fail2ban
echo "✓ Fail2ban: 3 failed SSH attempts = 24h ban"

# ── 4. Auto Security Updates ──
echo ""
echo "── Step 4: Auto Security Updates ──"

apt-get install -y -qq unattended-upgrades > /dev/null 2>&1

cat > /etc/apt/apt.conf.d/20auto-upgrades << 'EOF'
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
APT::Periodic::AutocleanInterval "7";
EOF

echo "✓ Auto-updates: security patches applied daily"

# ── 5. Swap (if not already present) ──
echo ""
echo "── Step 5: Swap ──"

if [ ! -f /swapfile ]; then
    fallocate -l 2G /swapfile
    chmod 600 /swapfile
    mkswap /swapfile > /dev/null
    swapon /swapfile
    echo '/swapfile none swap sw 0 0' >> /etc/fstab
    echo "✓ Swap: 2GB added"
else
    echo "✓ Swap: already exists"
fi

# ── Summary ──
echo ""
echo "╔═══════════════════════════════════════════════════╗"
echo "║  Hardening Complete                               ║"
echo "║                                                   ║"
echo "║  ✓ SSH: key-only, max 3 attempts                 ║"
echo "║  ✓ Firewall: 22, 80, 443 only                    ║"
echo "║  ✓ Fail2ban: brute force protection               ║"
echo "║  ✓ Auto-updates: security patches                 ║"
echo "║  ✓ Swap: 2GB stability buffer                    ║"
echo "║                                                   ║"
echo "║  ⚠️  TEST SSH ACCESS BEFORE CLOSING THIS SESSION  ║"
echo "║  Open a NEW terminal and verify you can connect.  ║"
echo "╚═══════════════════════════════════════════════════╝"
