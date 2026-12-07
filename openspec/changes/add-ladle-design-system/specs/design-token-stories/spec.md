## ADDED Requirements

### Requirement: Color token story
A foundations story SHALL display all color tokens from the design system, showing both light and dark values with their CSS variable names and rendered swatches.

#### Scenario: Color swatches rendered
- **WHEN** user opens the Colors foundation story in Ladle
- **THEN** swatches are displayed for background, foreground, primary, secondary, muted, accent, destructive, border, input, ring, and all chart colors with their variable names

### Requirement: Typography story
A foundations story SHALL display the font families (Geist, Geist Mono) and common text sizes used in the design system.

#### Scenario: Typography samples rendered
- **WHEN** user opens the Typography foundation story in Ladle
- **THEN** samples are displayed showing the sans and mono font families at various sizes with labels

### Requirement: Spacing and radius story
A foundations story SHALL display the border radius tokens (sm, md, lg, xl) and common spacing values.

#### Scenario: Radius tokens rendered
- **WHEN** user opens the Spacing foundation story in Ladle
- **THEN** visual samples are displayed for each radius token (sm, md, lg, xl) with their computed values
