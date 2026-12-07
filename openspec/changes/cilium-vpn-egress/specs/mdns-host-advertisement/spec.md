## ADDED Requirements

### Requirement: Host advertises itself via mDNS
The __HOMELAB_SITE_SITE_HOST_3__ host SHALL advertise its hostname over mDNS so that other devices on the local network can resolve `__HOMELAB_SITE_SITE_HOST_3__.local` without manual DNS configuration.

#### Scenario: Resolve __HOMELAB_SITE_SITE_HOST_3__.local from local network
- **WHEN** a device on the same LAN subnet sends an mDNS query for `__HOMELAB_SITE_SITE_HOST_3__.local`
- **THEN** __HOMELAB_SITE_SITE_HOST_3__ responds with its local IP address (__HOMELAB_SITE_LAN_ADDRESS_9__)

#### Scenario: Service persists across reboots
- **WHEN** __HOMELAB_SITE_SITE_HOST_3__ reboots
- **THEN** `avahi-daemon` starts automatically and mDNS advertisement resumes without manual intervention

### Requirement: mDNS provisioned via Ansible
The `avahi-daemon` installation and enablement SHALL be managed by a dedicated Ansible playbook so that the configuration is reproducible and idempotent.

#### Scenario: Playbook is idempotent
- **WHEN** the avahi Ansible playbook is run multiple times against __HOMELAB_SITE_SITE_HOST_3__
- **THEN** the result is the same each time with no errors or unintended side effects
