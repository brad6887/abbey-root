# Abbey Root CLI Reference

*Generated automatically from `config/cli/cli.yml`. Do not edit directly.*

## Overview

Abbey Root Toolkit

AI-assisted infrastructure lab and reusable project framework.

```text
abbey <command> [options]
```

## Core CLI

### `abbey doctor`

Run repository and environment health checks.

**Usage**

```text
abbey doctor
```

**Examples**

```text
abbey doctor
```

### `abbey help`

Show Abbey Root CLI help.

**Usage**

```text
abbey help
```

**Examples**

```text
abbey help
```

### `abbey init`

Create a new Abbey project from the default template.

**Usage**

```text
abbey init PATH [--name NAME] [--description TEXT] [--journal-policy POLICY] [--dry-run] [--yes] [--no-git]
```

**Examples**

```text
abbey init bread-pitt --name "Bread Pitt" --yes
abbey init notes --journal-policy optional --yes
```

### `abbey project`

Show the resolved active project and configuration context.

**Usage**

```text
abbey project show [--project PATH] [--config PATH]
```

**Subcommands**

- `show` - Show project, toolkit, and configuration resolution.
  - `abbey project show [--project PATH] [--config PATH]`

**Examples**

```text
abbey project show
abbey project show --config .abbey/image-roles.yml
```

### `abbey status`

Show local system, repository, and project metrics.

**Usage**

```text
abbey status
```

**Examples**

```text
abbey status
```

### `abbey validate`

Validate active-project and toolkit repository consistency.

**Usage**

```text
abbey validate
```

**Examples**

```text
abbey validate
```

### `abbey version`

Show project version and framework information.

**Usage**

```text
abbey version
```

**Examples**

```text
abbey version
```

## Workflow

### `abbey backlog`

Maintain generated backlog completion statistics.

**Usage**

```text
abbey backlog <command>
```

**Subcommands**

- `check` - Verify that generated backlog statistics are current.
  - `abbey backlog check`
- `refresh` - Refresh generated complete, pending, and total counts.
  - `abbey backlog refresh`

**Examples**

```text
abbey backlog refresh
abbey backlog check
```

### `abbey end`

Certify that the current Abbey session is complete.

**Usage**

```text
abbey end
```

**Examples**

```text
abbey end
```

### `abbey journal`

Create or open an Abbey Root journal entry.

**Usage**

```text
abbey journal <title>
```

**Examples**

```text
abbey journal "Architecture Framework Introduced"
```

### `abbey next`

Recommend the next focused Abbey engineering session.

**Usage**

```text
abbey next [init]
```

**Examples**

```text
abbey next
abbey next init
```

### `abbey review`

Review the current Abbey session and recurring review workflows.

**Usage**

```text
abbey review [recurring [--due | run REVIEW]]
```

**Examples**

```text
abbey review
abbey review recurring
abbey review recurring --due
abbey review recurring run documentation-audit
```

### `abbey session`

Start and review Abbey Root work sessions.

**Usage**

```text
abbey session [command]
```

**Subcommands**

- `capture` - Create or resume session artifacts using one resolved slug.
  - `abbey session capture --title TITLE [--slug SLUG]`
- `context` - Generate an upload-ready session context file.
  - `abbey session context [--stdout | --output FILE]`
- `review` - Review a selected session update or the oldest unreviewed update with Codex.
  - `abbey session review [file]`
- `start` - Show Abbey session startup information.
  - `abbey session`
- `update` - Create a session update with a title-derived or explicitly overridden slug.
  - `abbey session update --title TITLE [--slug SLUG]`

**Examples**

```text
abbey session
abbey session context
abbey session update --title "Abbey AI Decision Help"
abbey session capture --title "Guided Session Capture Workflow"
abbey session review
abbey session review docs/session-updates/2026-07-10-doctor-robert-plant-publishing-workflow.md
```

## Documentation

### `abbey docs`

Generate and verify deterministic project documentation.

**Usage**

```text
abbey docs <command>
```

**Subcommands**

- `check` - Verify tracked deterministic documentation without modifying it.
  - `abbey docs check`
- `generate` - Regenerate deterministic documentation from authoritative sources.
  - `abbey docs generate`

**Examples**

```text
abbey docs generate
abbey docs check
```

## AI and knowledge

### `abbey ai`

Start Abbey AI helper commands.

**Usage**

```text
abbey ai <command>
```

**Examples**

```text
abbey ai
```

### `abbey context`

Build or inspect Abbey AI context.

**Usage**

```text
abbey context <command>
```

**Examples**

```text
abbey context
```

### `abbey knowledge`

Build and view Abbey knowledge context.

**Usage**

```text
abbey knowledge <command>
```

**Examples**

```text
abbey knowledge build
```

## Structured research

### `abbey research`

Run structured research workflows and inspect formal research artifacts.

**Usage**

```text
abbey research <command>
```

**Subcommands**

- `create` - Create a controlled, review-ready research candidate.
  - `abbey research create --project PROJECT --type observation --corpus CORPUS --experiment EXPERIMENT --model MODEL --prompt FILE [--input FILE ...]`
- `discover` - Run resumable observation discovery across deterministic corpus batches.
  - `abbey research discover --model MODEL --prompt FILE --corpus FILE --batch-manifest FILE --output-dir DIR [--resume]`
- `promote` - Preview or confirm safe canonical observation promotion.
  - `abbey research promote RUN-ID [--confirm]`
- `review-init` - Create an undecided, hash-bound observation review record.
  - `abbey research review-init RUN-ID`
- `review-validate` - Validate a completed human observation review record.
  - `abbey research review-validate RUN-ID`
- `status` - Report formal research artifact relationships and chain status.
  - `abbey research status`
- `validate-discovery` - Validate a batch discovery manifest and exact corpus citations.
  - `abbey research validate-discovery --manifest FILE --corpus FILE --batch FILE`
- `validate-review` - Validate a machine-readable review manifest and exact corpus citations.
  - `abbey research validate-review --manifest FILE --corpus FILE`
- `voice` - Apply VOICE-MODEL-001 through an approved Facebook fact lock.
  - `abbey research voice apply --model MODEL --fact-lock FILE --output FILE --report FILE`

**Examples**

```text
abbey research --help
abbey research create --project voice-analysis --type observation --corpus CORPUS-001 --experiment EXP-001 --model gpt-oss:20b --prompt FILE --input FILE
abbey research review-init RUN-20260814-063002-0dab
abbey research review-validate RUN-20260814-063002-0dab
abbey research promote RUN-20260814-063002-0dab
abbey research run --help
abbey research validate-review --manifest FILE --corpus FILE
abbey research validate-discovery --manifest FILE --corpus FILE --batch FILE
abbey research discover --model MODEL --prompt FILE --corpus FILE --batch-manifest FILE --output-dir DIR --resume
abbey research status
```

## Lab infrastructure

### `abbey contributor`

Plan, provision, inspect, revoke, and purge contributor accounts.

**Usage**

```text
abbey contributor <command> <username>
```

**Subcommands**

- `apply` - Save active intent and create or restore explicitly entitled accounts.
  - `abbey contributor apply <username> [--check] [-K]`
- `plan` - Preview desired account state and Ansible changes without writes.
  - `abbey contributor plan <username> [--action apply|revoke|purge] [--remove-home] [-K]`
- `purge` - Save absent intent and delete accounts with explicit confirmation.
  - `abbey contributor purge <username> --confirm <username> [--remove-home] [--check] [-K]`
  - `--confirm USERNAME` - Required exact username confirmation.
  - `--remove-home` - Delete home and mailbox together with the managed account.
  - `--check` - Preview only without saving state or changing hosts.
- `revoke` - Save revoked intent and disable access while preserving accounts and homes.
  - `abbey contributor revoke <username> [--check] [-K]`
- `status` - Report desired versus actual account, SSH, groups, and Abbey sudo policy.
  - `abbey contributor status <username> [-K]`

**Examples**

```text
abbey contributor plan contributor-example
abbey contributor plan contributor-example --action revoke
abbey contributor apply contributor-example
abbey contributor status contributor-example
abbey contributor revoke contributor-example
abbey contributor purge contributor-example --confirm contributor-example
```

### `abbey git`

Audit and synchronize Git configuration across enrolled hosts.

**Usage**

```text
abbey git <command>
```

**Subcommands**

- `audit` - Verify Git policy, repository remotes, and GitHub SSH access.
  - `abbey git audit [--limit HOST_OR_GROUP]`
- `sync` - Install Git policy and normalize existing repository checkouts.
  - `abbey git sync [--check] [--limit HOST_OR_GROUP]`

**Examples**

```text
abbey git audit
abbey git sync --check
abbey git sync --limit ubuntu-dev01
```

### `abbey health`

Verify scoped observations and run approved Rocky collection windows.

**Usage**

```text
abbey health <command>
```

**Subcommands**

- `observe` - Validate one enrolled target and verify failed units, availability or the approved Edge DNS answer.
  - `abbey health observe --host HOST --check {failed-units,availability,dns} [--preflight-only]`
  - `--host` - One enrolled inventory alias. Groups and patterns are rejected.
  - `--check` - Choose failed-units, availability or dns (Edge only).
  - `--preflight-only` - Validate local scope and prerequisites without contacting the target.
- `refresh` - Observe one approved target and check or the full roster, then publish one complete report.
  - `abbey health refresh (--host HOST --check CHECK | --all)`
  - `--host` - One enrolled inventory alias with --check.
  - `--check` - One approved check for that host.
  - `--all` - All fifteen approved checks, once each.
- `round` - Collect and publish once in the approved controller window.
  - `abbey health round`

**Examples**

```text
abbey health observe --host ubuntu-dev01 --check failed-units --preflight-only
```

### `abbey lab`

Inspect and manage Abbey Root lab infrastructure.

**Usage**

```text
abbey lab <command>
```

**Subcommands**

- `check` - Run read-only health checks against managed lab hosts.
  - `abbey lab check`
- `patch` - Safely patch managed lab hosts with preflight, reboot, validation, logging, and notifications.
  - `abbey lab patch [--preflight-only|--yes]`
  - `--preflight-only` - Run the global patch preflight without installing updates or rebooting hosts.
  - `--yes` - Skip interactive confirmation for an intentional noninteractive patch run.

**Examples**

```text
abbey lab check
abbey lab patch --preflight-only
abbey lab patch
```

### `abbey remote`

Connect to named Abbey hosts through Tailscale.

**Usage**

```text
abbey remote <command>
```

**Subcommands**

- `connect` - Resolve a Tailscale peer IPv4 address and connect with SSH.
  - `abbey remote connect --name NAME [--user USER]`
  - `--name NAME` - Required Tailscale and Abbey inventory host name.
  - `--user USER` - Override the SSH user from the Abbey inventory.

**Examples**

```text
abbey remote connect --name ubuntu-dev01
abbey remote connect --name ubuntu-dev01 --user bcooke
```

### `abbey ssh`

Audit and synchronize SSH public keys across enrolled SSH trust members.

**Usage**

```text
abbey ssh <command>
```

**Subcommands**

- `audit` - Report node public-key authorization among SSH trust members.
  - `abbey ssh audit [--limit HOST_OR_GROUP]`
- `sync` - Synchronize Abbey node public keys through a managed authorized_keys block.
  - `abbey ssh sync [--check] [--limit HOST_OR_GROUP]`

**Examples**

```text
abbey ssh audit
abbey ssh sync --check
abbey ssh sync
abbey ssh sync --limit edge01
```

## Website

### `abbey site`

Build, run, and publish the active project's configured website.

**Usage**

```text
abbey site <command>
```

**Subcommands**

- `build` - Build or validate the configured site artifact.
  - `abbey site build`
- `publish` - Build and publish with explicit project-owned configuration.
  - `abbey site publish [--dry-run]`
- `restart` - Restart the Astro development server.
  - `abbey site restart`
- `start` - Start the Astro development server.
  - `abbey site start`
- `status` - Show the Astro development server status.
  - `abbey site status`
- `stop` - Stop the Astro development server.
  - `abbey site stop`
- `validate` - Validate configured media manifests and generated routes.
  - `abbey site validate`

**Examples**

```text
abbey site build
abbey site validate
abbey site publish --dry-run
abbey site publish
abbey site start
```

## Content management

### `abbey image`

Select images through fail-closed, project-owned content roles.

**Usage**

```text
abbey image <command>
```

**Subcommands**

- `select` - Select an image and assign it to a configured entity role.
  - `abbey image select <entity> <item> --role <role>`

**Examples**

```text
abbey image select plant martha-my-dear --role hero
```

### `abbey media`

Prepare project media through safe, configured workflows.

**Usage**

```text
abbey media <command>
```

**Subcommands**

- `publish` - Generate privacy-safe public derivatives from a named workflow.
  - `abbey media publish <workflow> [--dry-run]`
- `rename-exports` - Rename image/XMP pairs from captions and capture dates.
  - `abbey media rename-exports <directory> [--dry-run]`

**Examples**

```text
abbey media rename-exports ~/incoming/photos --dry-run
abbey media rename-exports ~/incoming/photos
abbey media publish starter_gallery --dry-run
abbey media publish starter_gallery
```

### `abbey newsroom`

Run project-configured newsroom workflows.

**Usage**

```text
abbey newsroom <command>
```

**Subcommands**

- `assign` - Run the active project's configured assignment engine.
  - `abbey newsroom assign [--date DATE] [--writer WRITER] [--category CATEGORY] [--entity ENTITY] [--count COUNT]`
- `generate` - Generate one article or batch all assignments using the active project's configured generator; batch mode skips existing drafts and reports all failures.
  - `abbey newsroom generate (<assignment-file> | --all) [--output PATH] [--model MODEL] [--repair-model MODEL] [--attempts COUNT] [--repair-temperature VALUE] [--repair-context COUNT]`

**Examples**

```text
abbey newsroom assign
abbey newsroom assign --date 2008-01 --writer martin-quist --category culture --count 3
abbey newsroom generate newsroom/assignments/2008-01-martin-quist-6259.yml
abbey newsroom generate --all
```

### `abbey plant`

Manage, validate, and publish plant workspaces.

**Usage**

```text
abbey plant <command>
```

**Subcommands**

- `hero` - Select the photograph assigned to a plant's hero role.
  - `abbey plant hero <slug>`
- `image-review` - Generate a private batch photo review without changing selections.
  - `abbey plant image-review [slug ...] [--candidates] [--output .abbey/DIR]`
- `index` - Select the photograph used on plant index pages.
  - `abbey plant index <slug>`
- `new` - Create a plant workspace from the canonical template.
  - `abbey plant new <slug> --name NAME --type TYPE [--status STATUS] [--date YYYY-MM-DD] [--photo FILE ...]`
- `publish` - Generate Astro content and copy selected public images.
  - `abbey plant publish <slug>`
- `rename-exports` - Compatibility wrapper for project-aware media export renaming.
  - `abbey plant rename-exports <directory> [--dry-run]`
- `update` - Interactively add a metadata-driven observation or apply an explicit scripted update.
  - `abbey plant update [--incoming DIR | <slug> --photo FILE --narrative TEXT [--title TITLE] [--care TEXT] [--status STATUS] [--date YYYY-MM-DD] [--dry-run]]`
- `update-batch` - Prepare, inspect, validate, or apply a reviewable multi-plant update worksheet.
  - `abbey plant update-batch <prepare|validate|slugs|apply> [options]`
- `validate` - Validate a plant workspace against the Plant Model.
  - `abbey plant validate <slug>`

**Examples**

```text
abbey plant new rocky-raccoon --name "Rocky Raccoon" --type orchid --photo incoming.jpg
abbey plant validate doctor-robert
abbey plant publish doctor-robert
abbey plant hero doctor-robert
abbey plant index doctor-robert
abbey plant update
abbey plant update doctor-robert --photo incoming.jpg --narrative "Firm leaves and active roots." --care "Watered."
abbey plant rename-exports ~/incoming/photos --dry-run
abbey plant update-batch prepare ~/incoming/photos --date 2026-08-02
abbey plant update-batch validate working/plant-updates/2026-08-02.yml
abbey plant update-batch slugs working/plant-updates/2026-08-02.yml
abbey plant update-batch apply working/plant-updates/2026-08-02.yml --dry-run
```

