# Importing leads from CSV

Leads > Import CSV, or inside a campaign: Leads > Add from CSV.

## Requirements

- One row per lead, first row is the header.
- An `email` column or a `linkedin_url` column is required. `first_name` is strongly recommended for personalisation.
  Any other column becomes a custom variable, e.g. `{{company}}`.
- **UTF-8** encoding. In Excel use *Save As > CSV UTF-8*. "Unicode Text" files are UTF-16 and are rejected.
  Wrong encoding shows names like `RenÃ©e`.
- Up to **10,000 rows** and **5 MB** per file. Split bigger lists.

## Why fewer leads than rows?

- Leads that already exist in the workspace with the same email are skipped as duplicates.
- Rows with neither an email nor a linkedin_url are skipped.

The import summary lists skipped rows and why. If an import is rejected as a whole, no leads are added.
