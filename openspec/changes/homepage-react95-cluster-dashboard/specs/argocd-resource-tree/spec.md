## ADDED Requirements

### Requirement: Resource Hierarchy Tree View
The dashboard SHALL display all resources managed by an ArgoCD application in a hierarchical tree, showing parent-child relationships and resource dependencies.

#### Scenario: User opens resource tree for application
- **WHEN** user selects an application and clicks "View Resources" or "Tree"
- **THEN** the system displays a tree view showing all resources (deployments, services, configmaps, etc.) with their hierarchical relationships

#### Scenario: Tree shows resource types with icons
- **WHEN** the resource tree is displayed
- **THEN** each resource is shown with an icon indicating its type (Pod, Deployment, Service, ConfigMap, etc.) and name

#### Scenario: User expands/collapses tree nodes
- **WHEN** user clicks the expand arrow next to a resource
- **THEN** child resources or related resources are revealed; clicking again collapses the subtree

### Requirement: Resource Status and Health
The dashboard SHALL show health and sync status for each individual resource in the tree.

#### Scenario: Resource health is color-coded
- **WHEN** the resource tree is displayed
- **THEN** each resource shows a status indicator: green (healthy), yellow (progressing), red (degraded), gray (unknown)

#### Scenario: User can see resource details
- **WHEN** user selects a resource in the tree
- **THEN** a side panel shows resource metadata: kind, name, namespace, creation time, current status

### Requirement: Resource-Level Diff
The dashboard SHALL allow viewing the diff for a specific resource, showing Git desired state vs. cluster actual state.

#### Scenario: User views resource diff
- **WHEN** user right-clicks a resource and selects "View Diff"
- **THEN** a diff panel appears showing the YAML differences between Git and cluster for that resource

#### Scenario: Diff includes metadata changes
- **WHEN** resource diff is displayed
- **THEN** it shows all property changes including labels, annotations, spec, and status fields

### Requirement: Resource Navigation and Filtering
The dashboard SHALL support searching and filtering resources within the tree by name, kind, or namespace.

#### Scenario: User searches for resource by name
- **WHEN** user types a resource name in the search box within the tree view
- **THEN** the tree filters to show only matching resources, with non-matching branches collapsed

#### Scenario: User filters by resource kind
- **WHEN** user selects resource kinds from a filter dropdown (Pods, Deployments, Services, etc.)
- **THEN** the tree displays only resources matching the selected kinds

#### Scenario: User filters by namespace
- **WHEN** user selects namespaces from a filter
- **THEN** the tree shows only resources in the selected namespaces

### Requirement: Resource Sync Control
The dashboard SHALL allow syncing individual resources from the tree view.

#### Scenario: User syncs a specific resource
- **WHEN** user right-clicks a resource and selects "Sync"
- **THEN** the system syncs that resource while leaving other application resources unchanged

#### Scenario: Sync result is shown immediately
- **WHEN** a resource sync completes
- **THEN** the resource's status updates in the tree, and a status message confirms success or shows error details
