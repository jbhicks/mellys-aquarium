/** @jsxImportSource @opentui/solid */
import { Plugin, usePlugin } from "@opencode/plugin/tui"
import fs from "node:fs"
import path from "node:path"
import { fileURLToPath } from "node:url"
import { For, Show, createMemo, createSignal, onCleanup } from "solid-js"
import { SyntaxStyle } from "@opentui/core"

type Story = {
  id: string
  priority: string
  status: string
  title: string
  short: string
  done: boolean
  verifies: string[]
}

// Text scan finds ids in prose too; explicit `stories:` tags in the VERIFY
// registry are merged on top of it (review_page.py, law 2026-11-23).
const VERIFY_ID = /V-\d+/
const STORIES_TAG = /"stories":\s*\[([^\]]*)\]/
const OPEN_MARK = /"status":\s*"open"/
const TOKEN = /\b[A-Z]+(?:-[A-Z]+)*-\d+[A-Za-z]?\b/g

/** An open sign-off as the sidebar understands it: what is owed, on which
 *  stories, and which stories your word unblocks next (registry `unblocks:`). */
type Verify = { vid: string; short: string; title: string; stories: string[]; unblocks: string[] }

const TITLE_RE = /"title":\s*"([^"]*)"/
const VERIFY_SHORT_RE = /"short":\s*"([^"]*)"/
const UNBLOCKS_TAG = /"unblocks":\s*\[([^\]]*)\]/

/** Open VERIFY items, read from the hub registry (single source of truth stays
 * in tools/review_page.py; the plugin never duplicates data). */
function parseOpenVerifies(dir: string): Verify[] {
  const file = path.join(dir, "tools", "review_page.py")
  if (!fs.existsSync(file)) return []
  const text = fs.readFileSync(file, "utf8")
  const out: Verify[] = []
  for (const chunk of text.split('"vid":').slice(1)) {
    if (!OPEN_MARK.test(chunk)) continue
    const vid = chunk.match(VERIFY_ID)?.[0]
    if (!vid) continue
    const stories = new Set<string>()
    for (const m of chunk.match(STORIES_TAG)?.[1]?.matchAll(TOKEN) ?? []) stories.add(m[0])
    for (const m of chunk.matchAll(TOKEN)) stories.add(m[0])
    const unblocks = new Set<string>()
    for (const m of chunk.match(UNBLOCKS_TAG)?.[1]?.matchAll(TOKEN) ?? []) unblocks.add(m[0])
    out.push({
      vid,
      short: chunk.match(VERIFY_SHORT_RE)?.[1] ?? "",
      title: chunk.match(TITLE_RE)?.[1] ?? "",
      stories: [...stories],
      unblocks: [...unblocks],
    })
  }
  return out.sort((a, b) => a.vid.localeCompare(b.vid, undefined, { numeric: true }))
}

/** Open VERIFY items per story id. */
function parseVerifies(verifies: Verify[], storyIDs: Set<string>): Map<string, string[]> {
  const out = new Map<string, string[]>()
  for (const v of verifies)
    for (const id of v.stories) {
      if (!storyIDs.has(id)) continue
      out.set(id, [...(out.get(id) ?? []), v.vid])
    }
  return out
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
type Panel = { stories: Story[]; open: Verify[] }

function parseStories(dir: string): Panel {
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
      verifies: [],
    })
  }
  // A registry-parsing failure may cost the flags, never the stories panel.
  let open: Verify[] = []
  try {
    open = parseOpenVerifies(dir)
  } catch (err) {
    console.warn("[roadmap] verify parse failed:", err)
  }
  const flags = parseVerifies(open, new Set(stories.map((s) => s.id)))
  for (const s of stories) s.verifies = flags.get(s.id) ?? []
  return { stories, open }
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

/** One colored glyph instead of a text badge: shape carries the state, color
 * reinforces it (shape+color, never color alone). */
function statusIcon(status: string): string {
  const s = status.toLowerCase()
  if (s.startsWith("done")) return "●"
  if (s.includes("ready")) return "◉"
  if (s.includes("in progress")) return "◐"
  if (s.includes("blocked")) return "✕"
  if (s.includes("verification")) return "◈"
  if (s.includes("deferred")) return "○"
  return "●"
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
  verifies: Verify[]
  dir: string
  theme: any
  renderer: any
  dialog: any
}) {
  const [pressed, setPressed] = createSignal<string | null>(null)
  const [showDone, setShowDone] = createSignal(false)

  // Attention-first: flagged stories lead the active list.
  const active = createMemo(() => {
    const a = props.stories.filter((s) => !s.done)
    return [...a.filter((s) => s.verifies.length > 0), ...a.filter((s) => s.verifies.length === 0)]
  })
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
      <text width={2} wrapMode="none" fg={statusColor(story.status, props.theme)}>
        {statusIcon(story.status)}
      </text>
      <text width={7} wrapMode="none" fg={props.theme?.semantic?.warning ?? "#f2cc60"}>
        {story.verifies.length > 0
          ? "⚑" + story.verifies[0] + (story.verifies.length > 1 ? `+${story.verifies.length - 1}` : "")
          : ""}
      </text>
      {/* Compact badge, not prose: the full title + status live in the click popup. */}
      <text width={8} wrapMode="none" fg={statusColor(story.status, props.theme)}>
        {story.short}
      </text>
      <text flexGrow={1} wrapMode="none" fg={muted()}>{story.priority}</text>
    </box>
  )

  return (
    <box flexDirection="column">
      <text bold wrapMode="none">
        <span style={{ fg: base() }}>{`Roadmap ${active().length}/${done().length}`}</span>
        {props.verifies.length > 0 && (
          <span style={{ fg: props.theme?.semantic?.warning ?? "#f2cc60" }}>
            {`  ⚑${props.verifies.length}`}
          </span>
        )}
      </text>

      {/* The human's queue: every open numbered verdict, with what each word unlocks.
          Live lanes are the AGENTS list's job (usage-meters plugin) — no duplicate here. */}
      <Show when={props.verifies.length > 0}>
        <text bold wrapMode="none" fg={props.theme?.semantic?.warning ?? "#f2cc60"}>
          {`⚑ NEEDS YOU (${props.verifies.length})`}
        </text>
        <For each={props.verifies}>
          {(v) => (
            <text wrapMode="none">
              <span style={{ fg: props.theme?.semantic?.warning ?? "#f2cc60" }}>{v.vid.padEnd(5)}</span>
              <span style={{ fg: base() }}>{v.short ? v.short.padEnd(14) : clip(v.title, 14)}</span>
              {v.unblocks.filter((u) => !v.stories.includes(u)).length > 0 && (
                <span style={{ fg: muted() }}>
                  {` →${v.unblocks.filter((u) => !v.stories.includes(u)).join(" ")}`}
                </span>
              )}
            </text>
          )}
        </For>
      </Show>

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
  // Registry edits must reach the panel without a TUI restart: re-parse on a
  // slow tick (file read + regex over one py file — trivially cheap).
  const [tick, setTick] = createSignal(0)
  const timer = setInterval(() => setTick((n) => n + 1), 60_000)
  onCleanup(() => clearInterval(timer))
  const panel = createMemo(() => (tick(), parseStories(dir())))

  return (
    <Show when={panel().stories.length > 0} fallback={<text>Roadmap: no stories in {dir()}</text>}>
      <RoadmapPanel
        stories={panel().stories}
        verifies={panel().open}
        dir={dir()}
        theme={context.theme}
        renderer={context.renderer}
        dialog={context.ui.dialog}
      />
    </Show>
  )
}

/**
 * Auto-clear the sidebar agent list: finished subagent sessions (anything with
 * a parent) archive themselves after a grace window, so the list shows today's
 * lanes, not every lane since the repo began. Archive is reversible
 * (PATCH archived:false) and follow-ups still reach the session — this only
 * clears the VIEW, never the history. Tune with GRACE_MIN.
 */
const GRACE_MIN = 30
const SWEEP_SEC = 300

function laneAutoClear(context: any): () => void {
  const archived = new Set<string>() // per-TUI-run memory; the API no-ops anyway
  const sweep = async () => {
    try {
      const sessions: any[] = context.data.session.list() ?? []
      const cutoff = Date.now() - GRACE_MIN * 60_000
      for (const s of sessions) {
        if (!s?.parentID || !s?.time?.idle) continue
        if (s.time.idle > cutoff) continue
        const dir = s.location?.directory ?? s.directory
        if (dir && path.resolve(dir) !== REPO) continue
        if (archived.has(s.id)) continue
        try {
          await context.client.session.update({ sessionID: s.id, archived: true })
          archived.add(s.id)
        } catch (err) {
          console.warn("[roadmap] lane archive failed:", s.id, err)
        }
      }
    } catch (err) {
      console.warn("[roadmap] lane sweep failed:", err)
    }
  }
  const first = setTimeout(sweep, 5_000)
  const timer = setInterval(sweep, SWEEP_SEC * 1000)
  return () => {
    clearTimeout(first)
    clearInterval(timer)
  }
}

export default Plugin.define({
  id: "aquarium.roadmap.tui",
  setup(context) {
    const stopAutoClear = laneAutoClear(context)
    const slot = context.ui.slot({
      prepend: "sidebar.content",
      render: ({ sessionID }) => <StoriesSlot sessionID={sessionID} />,
    })
    return () => {
      stopAutoClear()
      if (typeof slot === "function") slot()
    }
  },
})
