# Projects & Building Floor Hierarchy User Stories (`projects_floors_story.md`)

Domain: **Multi-Project Portfolio & Physical Building/Floor Hierarchy** (`/projects`).  
Primary Roles: **Owner / Super Admin**, **Site Engineer**, **Accounts & Sales**.

---

### `PRJ-1`: Multi-Project Portfolio Registration
**As an** Owner / Super Admin,  
**I want** to register and update multiple concurrent Ghaziabad developments with project name, unique code, plot address, plot area (sq.ft), floor count, start/target completion dates, and lifecycle status (`Planning`, `Under Construction`, `Completed`),  
**So that** all active residential and commercial sites are tracked from a single centralized portfolio.

---

### `PRJ-2`: Automatic Building Floor Stack Generation
**As an** Owner / Super Admin,  
**I want** the system to auto-generate a project's physical floor hierarchy (`Stilt / Basement`, `Ground Floor Shops`, and `Floors 1..N`) with planned unit counts when creating a project,  
**So that** construction checklists, material consumption, and unit sales grids immediately share a consistent building structure.

---

### `PRJ-3`: Custom Floor Addition & Duplicate Prevention
**As an** Owner / Super Admin,  
**I want** to add or remove individual floor levels on an existing project while preventing duplicate floor names within the same building,  
**So that** unique plot layouts (e.g., extra mezzanine, basement, or terrace levels) are accurately represented.

---

### `PRJ-4`: Role-Scoped Project Portfolio Visibility
**As a** Site Engineer or Accounts & Sales team member,  
**I want** to view my assigned projects and their floor stacks (with `Site Engineer` restricted to assigned projects when configured),  
**So that** each team member focuses only on the sites relevant to their daily responsibilities.
