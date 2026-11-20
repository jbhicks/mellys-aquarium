/** @jsxImportSource @opentui/solid */
import { Plugin } from "@opencode/plugin/tui"
import fs from "node:fs"
import path from "node:path"
import { For, createSignal } from "solid-js"
import { SyntaxStyle } from "@opentui/core"

type Story = {
  id: string
  priority: string
  status: string
  title: string
}

const ID_TO_FILE: Record<string, string> = {
  "FISH-ART": "fish-anatomy-and-art.md",
  "FISH-MOVE": "fish-motion.md",
  "FLEET": "fleet-palette-and-species.md",
  "REEF": "reef-and-water.md",
  "BAKE": "bake-pipeline.md",
  "ROKU": "roku-runtime.md",
  "LIB": "art-library.md",
  "LIFE": "creatures.md",
}

function storyFile(dir: string, id: string): string | null {
  const prefix = id.split("-")[0]
  const name = prefix ? ID_TO_FILE[prefix] : null
  if (!name) return null
  return path.join(dir, "docs", "stories", name)
}

function parseStories(dir: string): Story[] {
  const file = path.join(dir, "docs", "stories", "README.md")
  if (!fs.existsSync(file)) return []

  const stories: Story[] = []
  for (const line of fs.readFileSync(file, "utf8").split(/\r?\n/)) {
    if (!line.startsWith("|")) continue
    const cells = line
      .split("|")
      .map((s) => s.trim())
      .filter(Boolean)
    if (cells.length < 4) continue

    const [id, priority, status, title] = cells
    if (!id || /^ID$/i.test(id) || /^[-:|\s]+$/.test(id)) continue
    if (!/^[A-Z]+(?:-[A-Z]+)*-\d+$/.test(id)) continue

    stories.push({ id, priority, status, title })
  }
  return stories
}

function statusColor(status: string, theme: any): string {
  const s = status.toLowerCase()
  if (s.includes("ready")) return theme?.semantic?.success ?? "#7ee787"
  if (s.includes("done") || s.includes("closed") || s.includes("shipped") || s.includes("✅"))
    return "#56d364" // dimmer green than Ready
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
  stories: () => Story[]
  dir: string
  theme: any
  renderer: any
  dialog: any
}) {
  const [pressed, setPressed] = createSignal<string | null>(null)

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
    const story = props.stories().find((s) => s.id === id)!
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

  return (
    <box flexDirection="column" padding={1}>
      <text bold fg={props.theme?.text?.base ?? "#c9d1d9"}>Roadmap stories</text>
      <box flexDirection="column" paddingTop={1}>
        <For each={props.stories()}>
          {(story) => (
            <box
              flexDirection="row"
              key={story.id}
              onMouseDown={() => setPressed(story.id)}
              onMouseUp={() => {
                if (pressed() === story.id) openStory(story.id)
                setPressed(null)
              }}
            >
              <text width={12} fg={props.theme?.text?.muted ?? "#8b949e"}>
                {story.id}
              </text>
              <text width={8} fg={props.theme?.text?.muted ?? "#8b949e"}>
                {story.priority}
              </text>
              <text width={16} fg={statusColor(story.status, props.theme)}>
                {story.status}
              </text>
              <text flexGrow={1} fg={props.theme?.text?.base ?? "#c9d1d9"}>
                {story.title}
              </text>
            </box>
          )}
        </For>
      </box>
    </box>
  )
}

export default Plugin.define({
  id: "aquarium.roadmap.tui",
  setup(context) {
    const dir = context.location?.directory
    if (!dir) return

    const [stories, setStories] = createSignal(parseStories(dir))
    if (stories().length === 0) return
    // rows are the table; watch the dir (not the file) so git's rename-on-write
    // doesn't kill the watcher
    fs.watch(path.join(dir, "docs", "stories"), (_event, name) => {
      if (name === "README.md") setStories(parseStories(dir))
    })

    return context.ui.slot({
      append: "sidebar.content",
      render: () => (
        <RoadmapPanel
          stories={stories}
          dir={dir}
          theme={context.theme}
          renderer={context.renderer}
          dialog={context.ui.dialog}
        />
      ),
    })
  },
})
