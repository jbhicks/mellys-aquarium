/** @jsxImportSource @opentui/solid */
import { Plugin, usePlugin } from "@opencode/plugin/tui"
import fs from "node:fs"
import path from "node:path"
import { fileURLToPath } from "node:url"
import { For, Show, createMemo, createSignal } from "solid-js"
import { SyntaxStyle } from "@opentui/core"

type Story = {
  id: string
  priority: string
  status: string
  title: string
  short: string
  done: boolean
}

// Longest-prefix match: FISH-ART-07 must not be mistaken for a bare FISH id.
const FILE_BY_PREFIX: Record<string, string> = {
  "FISH-ART": "fish-anatomy-and-art.md",
  "FISH-MOVE": "fish-motion.md",
  "FLEET": "fleet-palette-and-species.md",
  "REEF": "reef-and-water.md",
  "BAKE": "bake-pipeline.md",
  "ROKU": "roku-runtime.md",
  "LIB": "art-library.md",
  "LIFE": "creatures.md",
  "SKIN": "fleet-palette-and-species.md", // closed stub lives in the palette story
  "TURN": "fish-motion.md", // closed stub lives in the motion story
}
const PREFIXES = Object.keys(FILE_BY_PREFIX).sort((a, b) => b.length - a.length)

function storyFile(dir: string, id: string): string | null {
  const prefix = PREFIXES.find((p) => id.startsWith(p + "-"))
  return prefix ? path.join(dir, "docs", "stories", FILE_BY_PREFIX[prefix]) : null
}

/** Single-line clipping; avoids row wraps that steal sidebar height. */
function clip(s: string, n: number): string {
  const text = s.replace(/\s+/g, " ").trim()
  return text.length <= n ? text : text.slice(0, n - 1) + "…"
}

/** The index keeps rich status prose for humans; the sidebar shows a badge. */
function statusBits(status: string): { short: string; done: boolean } {
  const s = status.toLowerCase()
  if (s.startsWith("done")) return { short: "DONE", done: true }
  if (s.includes("blocked")) return { short: "BLOCK", done: false }
  if (s.includes("verification")) return { short: "VERIFY", done: false }
  if (s.includes("in progress")) return { short: "ACTIVE", done: false }
  if (s.includes("ready")) return { short: "READY", done: false }
  if (s.includes("deferred")) return { short: "DEFER", done: false }
  return { short: clip(status.toUpperCase(), 6), done: false }
}

/**
 * Read the stories index by HEADER NAME, not column position: the table has
 * gained an Approval column and REEF-06a-style suffixed ids. Positional parsing
 * silently showed the approval number as the story title and dropped 06a.
 */
function parseStories(dir: string): Story[] {
  const file = path.join(dir, "docs", "stories", "README.md")
  if (!fs.existsSync(file)) return []

  const stories: Story[] = []
  let col: { id: number; priority: number; status: number; title: number } | null = null
  for (const line of fs.readFileSync(file, "utf8").split(/\r?\n/)) {
    if (!line.startsWith("|")) continue
    const cells = line.split("|").slice(1, -1).map((s) => s.trim())
    if (!col) {
      const lower = cells.map((s) => s.toLowerCase())
      const id = lower.indexOf("id")
      const title = lower.indexOf("story")
      if (id >= 0 && title >= 0) {
        col = {
          id,
          priority: Math.max(0, lower.indexOf("priority")),
          status: Math.max(0, lower.indexOf("status")),
          title,
        }
      }
      continue
    }
    const id = cells[col.id] ?? ""
    if (!/^[A-Z]+(?:-[A-Z]+)*-\d+[A-Za-z]?$/.test(id)) continue
    const status = cells[col.status] ?? ""
    const bits = statusBits(status)
    stories.push({
      id,
      priority: cells[col.priority] ?? "",
      status,
      title: cells[col.title] ?? "",
      short: bits.short,
      done: bits.done,
    })
  }
  return stories
}

function statusColor(status: string, theme: any): string {
  const s = status.toLowerCase()
  if (s.startsWith("done")) return theme?.semantic?.success ?? "#7ee787"
  if (s.includes("ready")) return theme?.semantic?.success ?? "#7ee787"
  if (s.includes("in progress")) return theme?.semantic?.warning ?? "#f2cc60"
  if (s.includes("blocked")) return theme?.semantic?.danger ?? "#ff7b72"
  if (s.includes("verification")) return theme?.semantic?.info ?? "#79c0ff"
  if (s.includes("deferred")) return theme?.text?.muted ?? "#8b949e"
  return theme?.text?.base ?? "#c9d1d9"
}

function StoryPopup(props: {
  story: Story
  text: string
  theme: any
  renderer: any
  close: () => void
}) {
  const style = SyntaxStyle.fromStyles(
    { default: { fg: props.theme?.text?.base ?? "#c9d1d9" } },
    props.renderer.nativeScene
  )
  return (
    <box flexDirection="column" width="100%" height="100%" padding={1}>
      <box flexDirection="row" marginBottom={1}>
        <text bold flexGrow={1} fg={props.theme?.text?.base ?? "#c9d1d9"}>
          {props.story.id} — {props.story.title}
        </text>
        <text
          fg={props.theme?.semantic?.info ?? "#79c0ff"}
          onMouseDown={props.close}
        >
          [ close ]
        </text>
      </box>
      <box flexGrow={1}>
        <markdown content={props.text} syntaxStyle={style} />
      </box>
    </box>
  )
}

function RoadmapPanel(props: {
  stories: Story[]
  dir: string
  theme: any
  renderer: any
  dialog: any
}) {
  const [pressed, setPressed] = createSignal<string | null>(null)
  const [showDone, setShowDone] = createSignal(false)

  const active = createMemo(() => props.stories.filter((s) => !s.done))
  const done = createMemo(() => props.stories.filter((s) => s.done))
  const muted = () => props.theme?.text?.muted ?? "#8b949e"
  const base = () => props.theme?.text?.base ?? "#c9d1d9"

  const openStory = (id: string) => {
    const file = storyFile(props.dir, id)
    if (!file || !fs.existsSync(file)) {
      props.dialog.show(() => (
        <text fg={props.theme?.semantic?.danger ?? "#ff7b72"}>
          Story file not found for {id}
        </text>
      ))
      return
    }
    const story = props.stories.find((s) => s.id === id)!
    const text = fs.readFileSync(file, "utf8")
    props.dialog.set({ size: "large", centered: true })
    props.dialog.show(
      () => (
        <StoryPopup
          story={story}
          text={text}
          theme={props.theme}
          renderer={props.renderer}
          close={() => props.dialog.clear()}
        />
      ),
      () => {}
    )
  }

  const row = (story: Story, titleFg: string) => (
    <box
      flexDirection="row"
      height={1}
      overflow="hidden"
      key={story.id}
      onMouseDown={() => setPressed(story.id)}
      onMouseUp={() => {
        if (pressed() === story.id) openStory(story.id)
        setPressed(null)
      }}
    >
      <text width={12} wrapMode="none" fg={muted()}>{story.id}</text>
      <text width={6} wrapMode="none" fg={statusColor(story.status, props.theme)}>
        {story.short}
      </text>
      <text flexGrow={1} wrapMode="none" fg={titleFg}>{clip(story.title, 22)}</text>
    </box>
  )

  return (
    <box flexDirection="column">
      <text bold wrapMode="none" fg={base()}>Roadmap {active().length}/{done().length}</text>

      <box flexDirection="column">
        <For each={active()}>{(story) => row(story, base())}</For>
      </box>

      <box
        flexDirection="row"
        height={1}
        overflow="hidden"
        onMouseDown={() => setPressed("__done__")}
        onMouseUp={() => {
          if (pressed() === "__done__") setShowDone(!showDone())
          setPressed(null)
        }}
      >
        <text wrapMode="none" fg={muted()}>
          {showDone() ? "[-]" : "[+]"} Done ({done().length})
        </text>
      </box>
      <For each={showDone() ? done() : []}>{(story) => row(story, muted())}</For>
    </box>
  )
}

// This file lives at <repo>/.opencode/plugins/roadmap/tui.tsx.
const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../..")

function projectDir(context: ReturnType<typeof usePlugin>, sessionID?: string): string {
  const session = sessionID ? context.data.session.get(sessionID) : undefined
  const fromSession = session?.directory
  if (fromSession && fs.existsSync(path.join(fromSession, "docs", "stories", "README.md"))) return fromSession
  const fromLocation = context.location?.directory ?? context.data.location.default()?.directory
  if (fromLocation && fs.existsSync(path.join(fromLocation, "docs", "stories", "README.md"))) return fromLocation
  return REPO
}

function StoriesSlot(props: { sessionID?: string }) {
  const context = usePlugin()
  const dir = createMemo(() => projectDir(context, props.sessionID))
  const stories = createMemo(() => parseStories(dir()))

  return (
    <Show when={stories().length > 0} fallback={<text>Roadmap: no stories in {dir()}</text>}>
      <RoadmapPanel
        stories={stories()}
        dir={dir()}
        theme={context.theme}
        renderer={context.renderer}
        dialog={context.ui.dialog}
      />
    </Show>
  )
}

export default Plugin.define({
  id: "aquarium.roadmap.tui",
  setup(context) {
    return context.ui.slot({
      prepend: "sidebar.content",
      render: ({ sessionID }) => <StoriesSlot sessionID={sessionID} />,
    })
  },
})
