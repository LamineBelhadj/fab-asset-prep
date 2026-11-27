# fab-asset-prep v1.0.0

First release.

- Full workflow: inspect → scale/facing → prepare/export (FBX, GLB, Blender) → per-format zips → fresh-unzip verification → reference renders → listing text
- Removes AI-tool names, uuid-like IDs and personal paths from exported files
- Floating-island cleanup is report-only by default (`"delete": true` to remove)
- Fix guide: spikes, inside-out faces, mirroring a broken side, see-through gaps, texture inpainting
- Listing guide: honest badges, AI-image prompts, description template, tags, Fab form values, pricing

**Install:** download `fab-asset-prep.skill` below and open it in the Claude app (Save skill), or copy the `fab-asset-prep` folder into `~/.claude/skills/` for Claude Code.

Tested with Blender 5.2 on Windows.
