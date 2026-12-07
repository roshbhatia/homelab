## ADDED Requirements

### Requirement: Core component stories exist
Stories SHALL be created for the following core components: Button, Card, Badge, Input, Dialog, Table, Tabs. Each story file SHALL be co-located with its component as `<component>.stories.tsx` in `src/components/ui/`.

#### Scenario: Button stories show variants
- **WHEN** user opens the Button story in Ladle
- **THEN** stories are displayed for default, secondary, destructive, outline, ghost, and link variants

#### Scenario: Card stories show composition
- **WHEN** user opens the Card story in Ladle
- **THEN** stories are displayed showing Card with Header, Title, Description, Content, and Footer

#### Scenario: Badge stories show variants
- **WHEN** user opens the Badge story in Ladle
- **THEN** stories are displayed for default, secondary, destructive, and outline variants

#### Scenario: Input stories show states
- **WHEN** user opens the Input story in Ladle
- **THEN** stories are displayed for default, with placeholder, disabled, and with label states

#### Scenario: Dialog stories show open state
- **WHEN** user opens the Dialog story in Ladle
- **THEN** a story is displayed with a trigger button that opens a Dialog with header, description, and footer

#### Scenario: Table stories show data
- **WHEN** user opens the Table story in Ladle
- **THEN** a story is displayed with a Table containing headers, rows, and cells with sample data

#### Scenario: Tabs stories show switching
- **WHEN** user opens the Tabs story in Ladle
- **THEN** a story is displayed with TabsList, TabsTrigger, and TabsContent showing multiple panels
