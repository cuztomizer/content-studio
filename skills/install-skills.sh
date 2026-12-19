#!/usr/bin/env bash
# Lists (default) or runs (--run) the install commands for every verified skills.sh skill in this repo.
# Default is list-only so nothing is installed by accident.
set -euo pipefail
MODE="${1:-list}"
cmds=(
  "npx skills add social-media-skills/skills --skill short-form-video-script"
  "npx skills add social-media-skills/skills --skill hook-writer"
  "npx skills add social-media-skills/skills --skill storytelling-and-narrative"
  "npx skills add social-media-skills/skills --skill youtube-shorts"
  "npx skills add social-media-skills/skills --skill scripting-and-storyboarding"
  "npx skills add samber/cc-skills --skill copywriting-hooks"
  "npx skills add zenstory-ai/drama-skills --skill short-drama-write"
  "npx skills add jtydhr88/screenwriting-skills --skill sw-sitcom-comedy"
  "npx skills add social-media-skills/skills --skill thumbnail-design"
  "npx skills add charlie947/social-media-skills --skill youtube-thumbnail"
  "npx skills add higgsfield-ai/skills --skill higgsfield-youtube-thumbnail"
  "npx skills add svenkatreddy/universal-video-skills --skill character-consistency"
  "npx skills add jimliu/baoyu-skills --skill baoyu-comic"
  "npx skills add iart-ai/motion-design-skills --skill animation-principles"
  "npx skills add zenstory-ai/drama-skills --skill short-drama-storyboard"
  "npx skills add elevenlabs/skills --skill text-to-speech"
  "npx skills add elevenlabs/skills --skill speech-to-text"
  "npx skills add elevenlabs/skills --skill dubbing"
  "npx skills add elevenlabs/skills --skill sound-effects"
  "npx skills add social-media-skills/skills --skill ai-voiceover"
  "npx skills add iamaanahmad/agents-video-editing-skills --skill audio-mixing"
  "npx skills add calesthio/generative-media-skills --skill audio-mixing-mastering"
  "npx skills add prime-skills/runcomfy-agent-skills --skill lipsync"
  "npx skills add heygen-com/hyperframes --skill media-use"
  "npx skills add remotion-dev/skills --skill remotion-best-practices"
  "npx skills add remotion-dev/skills --skill remotion-captions"
  "npx skills add remotion-dev/skills --skill remotion-render"
  "npx skills add digitalsamba/agent-video-toolkit --skill ffmpeg"
  "npx skills add kajisho5/ffmpeg-skill --skill ffmpeg-skill"
  "npx skills add iamaanahmad/agents-video-editing-skills --skill vertical-shorts"
  "npx skills add social-media-skills/skills --skill youtube-publishing-and-metadata"
  "npx skills add kostja94/marketing-skills --skill youtube-seo"
  "npx skills add zenstory-ai/drama-skills --skill short-drama-review"
  "npx skills add openmontageinc/openmontage --skill character-animation-qa"
)
for c in "${cmds[@]}"; do
  if [[ "$MODE" == "--run" ]]; then echo "+ $c"; eval "$c"; else echo "$c"; fi
done
if [[ "$MODE" != "--run" ]]; then echo; echo "List only. Re-run with --run to install."; fi
