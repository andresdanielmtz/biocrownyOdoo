# BioCrowny Manufacturing — Odoo Module

A complete Odoo 19 module for managing detergent & cleaning formula manufacturing. Includes shipment-based product registration, production tracking, quality control, interactive dashboards, and AI-powered insights via Google Gemini Pro 2.5.

---

## Table of Contents

1. [What You Need](#what-you-need)
2. [Installing Odoo 19 (First Time)](#installing-odoo-19-first-time)
3. [Installing This Module](#installing-this-module)
4. [Setting Up the Gemini AI Key](#setting-up-the-gemini-ai-key)
5. [Using the Module](#using-the-module)
6. [Module Overview](#module-overview)
7. [Troubleshooting](#troubleshooting)

---

## What You Need

| Requirement | Version |
|---|---|
| Python | 3.10+ |
| PostgreSQL | 14+ |
| Odoo | 19.0 (Community or Enterprise) |
| OS | macOS, Linux, or Windows (WSL recommended) |

---

## Installing Odoo 19 (First Time)

> If you already have Odoo 19 running, skip to [Installing This Module](#installing-this-module).

### Step 1 — Install PostgreSQL

```bash
# macOS (using Homebrew)
brew install postgresql@14
brew services start postgresql@14

# Create the Odoo database user (use YOUR macOS username)
createuser -s -U $(whoami) odoo
```

If `createuser` gives a "role already exists" error, that's fine — move on.

### Step 2 — Clone Odoo 19

```bash
# Pick a folder for Odoo (~/odoo)
cd ~
git clone https://github.com/odoo/odoo.git --depth 1 --branch 19.0 odoo
```

### Step 3 — Create a Python virtual environment

```bash
cd ~/odoo
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

> **Tip:** On macOS you may need `xcode-select --install` first for compiling some Python packages.

### Step 4 — Run Odoo for the first time

```bash
# Still inside ~/odoo with venv activated
python odoo-bin --addons-path=addons -d odoo19 -i base
```

This creates a database called `odoo19` and installs the base module. It will take a minute or two. When you see a line like:

```
INFO odoo19 odoo.modules.loading: 1 modules loaded in X.XXs ...
```

Odoo is ready. Open your browser and go to:

```
http://localhost:8069
```

You'll see the Odoo login screen. The default credentials are:

| Field | Value |
|---|---|
| Email | `admin` |
| Password | `admin` |

Press **Ctrl+C** in the terminal to stop the server when you're done.

---

## Installing This Module

### Step 1 — Copy the module into Odoo's addons path

You have two options:

**Option A — Symlink (recommended, keeps your code separate):**

```bash
ln -s /Users/autummata/dev/biocrownyOdoo/biocrowny_manufacturing ~/odoo/addons/biocrowny_manufacturing
```

**Option B — Copy directly:**

```bash
cp -r /Users/autummata/dev/biocrownyOdoo/biocrowny_manufacturing ~/odoo/addons/
```

### Step 2 — Start Odoo with the module

```bash
cd ~/odoo
source venv/bin/activate
python odoo-bin --addons-path=addons -d odoo19 -u biocrowny_manufacturing
```

> The `-u` flag tells Odoo to update (install) the module on startup.

### Step 3 — Activate the module from the UI (alternative)

If you prefer the GUI approach:

1. Start Odoo normally: `python odoo-bin --addons-path=addons -d odoo19`
2. Log in at `http://localhost:8069`
3. Go to **Apps** in the top menu
4. Remove the "Apps" filter in the search bar, then search for **BioCrowny**
5. Click **Install** on the "BioCrowny Manufacturing" card

After installation, a new **BioCrowny** menu appears in the top navigation bar.

---

## Setting Up the Gemini AI Key

The AI Assistant feature needs a **Google Gemini API key** to work.

### Get a free API key

1. Go to [Google AI Studio](https://aistudio.google.com/app/apikey)
2. Sign in with your Google account
3. Click **Create API Key**
4. Copy the key (it looks like `AIzaSy...`)

### Add the key to Odoo

1. In Odoo, turn on **Developer Mode**:
   - Go to **Settings** (gear icon at top)
   - Scroll to the very bottom
   - Click **Activate the developer mode**
2. Go to **Settings → Technical → Parameters → System Parameters**
3. Click **New** and fill in:

   | Field | Value |
   |---|---|
   | Key | `biocrowny_manufacturing.gemini_api_key` |
   | Value | *(paste your Gemini API key here)* |

4. Click **Save**

The AI Assistant is now ready to use.

---

## Using the Module

After installation, click the **BioCrowny** menu in the top navigation bar. You'll see these sections:

### Dashboard

The main overview of your business. Shows:

- **KPI cards** — total shipments, monthly shipments, pending/delivered counts, revenue
- **Recent shipments** table
- **Stock alerts** for low materials
- **Tabs** to switch between Overview, Shipments, Production, Quality, and AI Assistant

### Shipments (this is where you register products)

Products are tracked as **shipments**, not individual items. Each shipment represents a batch of products going out (or coming in).

**To create a new shipment:**

1. Go to **BioCrowny → Shipments → Shipments**
2. Click **New**
3. Fill in the details:
   - **Customer** — who it's going to
   - **Shipment Type** — Outbound (going out), Inbound (coming in), Internal (between warehouses), or Return
   - **Carrier / Tracking Number** — logistics info
4. Under the **Shipment Lines** tab, click **Add a line** to add products:
   - Pick a **Formula** (the product)
   - Set **Quantity**, **Lot Number**, etc.
5. Click **Confirm** to register the shipment

The **Registered At** timestamp is automatically set when you create the shipment. You can see it on the form along with who registered it.

**Shipment workflow:** Draft → Confirmed → Packed → Shipped → In Transit → Delivered

### Product Formulas

Your detergent and cleaning product recipes.

1. Go to **BioCrowny → Products → Formulas**
2. Click **New**
3. Fill in name, category (Liquid Detergent, Powder, Bleach, etc.), and the raw materials with their quantities
4. Costs and margins are calculated automatically

**Formula workflow:** Draft → Testing → Approved → Production → Discontinued

### Raw Materials

The ingredients you use to make your products.

1. Go to **BioCrowny → Products → Raw Materials**
2. Add materials with their stock quantities, unit cost, and supplier
3. The system shows stock status (In Stock / Low Stock / Out of Stock) automatically

### Production Batches

Track individual manufacturing runs.

1. Go to **BioCrowny → Production → Batches**
2. Link a batch to a formula, set planned quantity
3. Track actual output, yield percentage, and costs
4. Move through states: Planned → In Progress → Quality Check → Completed/Rejected

### Quality Control

Log quality checks on your batches.

1. Go to **BioCrowny → Quality → Quality Checks**
2. Select a batch and check type (pH Test, Viscosity, Visual Inspection, etc.)
3. Enter results — pH pass/fail is calculated automatically based on tolerances
4. Mark as Passed or Failed

### Customers & Suppliers

Manage your business contacts.

- **Customers:** Go to **BioCrowny → Contacts → Customers** — track orders, revenue, credit limits
- **Suppliers:** Go to **BioCrowny → Contacts → Suppliers** — track ratings, certifications, lead times

### AI Assistant

Ask questions about your manufacturing data using natural language.

1. Go to **BioCrowny → AI Assistant → Ask AI** (or use the AI tab in the Dashboard)
2. Type a question like:
   - *"What is our production yield this month?"*
   - *"Which raw materials are running low?"*
   - *"Suggest ways to reduce costs for our liquid detergent formula"*
3. Click **Send** — the AI analyzes your actual data and responds

---

## Module Overview

### File Structure

```
biocrowny_manufacturing/
├── __manifest__.py            # Module metadata & dependencies
├── __init__.py                # Root imports
├── models/                    # Data models (Python)
│   ├── product_formula.py     # Formulas & recipe lines
│   ├── raw_material.py        # Ingredient inventory
│   ├── production_batch.py    # Manufacturing batches
│   ├── shipment.py            # Shipment registration (core)
│   ├── quality_control.py     # QC checks
│   ├── customer.py            # Customer records
│   ├── supplier.py            # Supplier records
│   ├── ai_assistant.py        # Gemini AI integration
│   └── dashboard.py           # Dashboard data provider
├── views/                     # UI definitions (XML)
│   ├── menu_views.xml         # Main menu structure
│   ├── shipment_views.xml     # Shipment forms, lists, kanban
│   ├── dashboard_views.xml    # Dashboard client action
│   └── ...                    # Views for each model
├── wizard/                    # AI query popup wizard
├── controllers/               # Web endpoints (dashboard data, AI queries)
├── security/                  # User groups & access rights
├── data/                      # Auto-numbering sequences
└── static/                    # Frontend assets
    ├── src/js/dashboard.js    # Dashboard OWL component
    ├── src/css/dashboard.css  # Dashboard styling
    └── src/xml/               # OWL templates
```

### Key Features Summary

| Feature | Description |
|---|---|
| Shipment Registration | Products tracked as shipments with automatic timestamps |
| Formula Management | Recipe builder with cost/margin calculations |
| Production Tracking | Batch manufacturing with yield analysis |
| Quality Control | pH testing, visual inspections, pass/fail scoring |
| AI Assistant | Google Gemini Pro 2.5 answers questions about your data |
| Dashboard | KPI cards, charts, tables — all in one view |
| Auto-numbering | `SHIP-00001`, `FRM-0001`, `BATCH-00001`, etc. |
| Audit Trail | `registered_at`, `registered_by`, Odoo chatter on every record |

---

## Troubleshooting

### "Module not found" when searching in Apps

- Make sure the module folder is inside Odoo's `addons` directory (or symlinked there)
- Remove the default "Apps" filter in the search bar — just type "BioCrowny"
- Restart Odoo and try again

### PostgreSQL connection error

```
connection to server on socket "/tmp/.s.PGSQL.5432" failed
```

PostgreSQL isn't running. Start it:

```bash
# macOS
brew services start postgresql@14

# Linux
sudo systemctl start postgresql
```

### Python package errors during `pip install`

Make sure you're in the virtual environment:

```bash
source ~/odoo/venv/bin/activate
```

On macOS, if you get build errors, install Xcode command line tools:

```bash
xcode-select --install
```

### AI Assistant says "API key not configured"

You haven't added the Gemini key yet. Follow the steps in [Setting Up the Gemini AI Key](#setting-up-the-gemini-ai-key).

### AI Assistant says "Error communicating with AI"

- Check your internet connection
- Verify the API key is correct (no extra spaces)
- The free Gemini tier has rate limits — wait a moment and try again

### Port 8069 already in use

Another Odoo instance (or another program) is using that port. Either stop it or run on a different port:

```bash
python odoo-bin --addons-path=addons -d odoo19 --http-port=8070
```

Then go to `http://localhost:8070` instead.

---

## Quick Reference — Common Commands

```bash
# Start Odoo
cd ~/odoo && source venv/bin/activate
python odoo-bin --addons-path=addons -d odoo19

# Start Odoo and update this module (after code changes)
python odoo-bin --addons-path=addons -d odoo19 -u biocrowny_manufacturing

# Start with debug logging
python odoo-bin --addons-path=addons -d odoo19 --log-level=debug
```

---

*Built for BioCrowny — Detergent & Cleaning Formula Manufacturing*
