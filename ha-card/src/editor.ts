import { LitElement, html, nothing, type TemplateResult } from "lit";
import { strings, type Strings } from "./i18n";
import type { CardConfig, EntryInfo, Hass, ListsResult, TaskList } from "./types";

/** Lista z konfiguracji karty: id, encja todo.* albo nazwa. */
export function findList(lists: TaskList[], ref: string): TaskList | undefined {
  const name = ref.trim().toLowerCase();
  return lists.find((l) => l.id === ref || l.entity_id === ref) ?? lists.find((l) => l.name.toLowerCase() === name);
}

let haEditors: Promise<void> | undefined;

/** Formularze i pola HA (ha-form, ha-icon-picker) ładują się leniwie, razem z edytorem karty przycisku. */
export function loadHaEditors(): Promise<void> {
  haEditors ??= (async () => {
    try {
      const helpers = await (window as unknown as { loadCardHelpers?: () => Promise<any> }).loadCardHelpers?.();
      const card = await helpers?.createCardElement({ type: "button", entity: "sun.sun" });
      await card?.constructor?.getConfigElement?.();
    } catch {
      /* element pojawi się, gdy HA załaduje go sam */
    }
  })();
  return haEditors;
}

/** Edytor karty: najpierw przestrzeń, potem lista z tej przestrzeni. Puste pola to kafelki pierwszej przestrzeni. */
export class OurMattersCardEditor extends LitElement {
  static properties = {
    hass: { attribute: false },
    _config: { state: true },
    _entries: { state: true },
    _lists: { state: true },
  };

  declare hass: Hass;
  declare _config?: CardConfig;
  declare _entries?: EntryInfo[];
  /** Listy przestrzeni `_listsOf`; puste pole oznacza, że jeszcze się ładują. */
  declare _lists?: TaskList[];
  private _listsOf?: string;

  setConfig(config: CardConfig): void {
    this._config = config;
  }

  protected updated(): void {
    if (!this.hass || !this._config) return;
    if (!this._listsOf) void loadHaEditors();
    const wanted = this._config.entry_id ?? "";
    if (this._listsOf !== `entry:${wanted}`) {
      this._listsOf = `entry:${wanted}`;
      void this._load(wanted);
    }
  }

  private async _load(entryId: string): Promise<void> {
    this._lists = undefined;
    const [entries, lists] = await Promise.all([
      this.hass.callWS<EntryInfo[]>({ type: "ourmatters/entries" }).catch(() => []),
      this.hass
        .callWS<ListsResult>({ type: "ourmatters/lists", ...(entryId ? { entry_id: entryId } : {}) })
        .then((r) => r.lists)
        .catch(() => []),
    ]);
    // W międzyczasie wybrano inną przestrzeń.
    if (this._listsOf !== `entry:${entryId}`) return;
    this._entries = entries;
    this._lists = lists;
  }

  private get _t(): Strings["editor"] {
    return strings(this.hass?.language).editor;
  }

  protected render(): TemplateResult | typeof nothing {
    const config = this._config;
    if (!this.hass || !config || !this._entries) return nothing;
    const list = config.list ? findList(this._lists ?? [], config.list) : undefined;
    return html`<ha-form
      .hass=${this.hass}
      .data=${{ ...config, list: list?.id ?? config.list }}
      .schema=${this._schema(config, this._entries, list)}
      .computeLabel=${(s: { name: string }) => this._t.labels[s.name as keyof Strings["editor"]["labels"]] ?? s.name}
      .computeHelper=${(s: { name: string }) => this._t.helpers[s.name as keyof Strings["editor"]["helpers"]]}
      @value-changed=${this._changed}
    ></ha-form>`;
  }

  private _schema(config: CardConfig, entries: EntryInfo[], list: TaskList | undefined): Record<string, unknown>[] {
    const select = (options: { value: string; label: string }[], extra = {}) => ({ select: { mode: "dropdown", options, ...extra } });
    const spaces = entries.map((e) => ({ value: e.entry_id, label: e.title }));
    const missingSpace = !!config.entry_id && !entries.some((e) => e.entry_id === config.entry_id);
    if (missingSpace) spaces.push({ value: config.entry_id!, label: this._t.missing(config.entry_id!) });
    const all = this._lists ?? [];
    const lists = all.map((l) => {
      // Dwie listy o tej samej nazwie rozróżnia encja.
      const twin = all.some((x) => x.id !== l.id && x.name === l.name);
      return { value: l.id, label: twin && l.entity_id ? `${l.name} (${l.entity_id})` : l.name };
    });
    if (config.list && !list) lists.push({ value: config.list, label: this._lists ? this._t.missing(config.list) : config.list });
    return [
      ...(entries.length > 1 || missingSpace ? [{ name: "entry_id", selector: select(spaces) }] : []),
      { name: "list", selector: select(lists) },
      ...(config.list
        ? []
        : [
            {
              name: "types",
              selector: select([{ value: "shopping", label: this._t.shopping }, { value: "todo", label: this._t.todo }], { mode: "list", multiple: true }),
            },
          ]),
      { name: "title", selector: { text: {} } },
      { name: "show_done", selector: { boolean: {} } },
    ];
  }

  private _changed(ev: CustomEvent<{ value: CardConfig }>): void {
    ev.stopPropagation();
    const before = this._config!;
    const config: CardConfig = { ...ev.detail.value };
    if ((config.entry_id || undefined) !== before.entry_id) {
      // Lista należała do poprzedniej przestrzeni.
      delete config.list;
    } else if (config.list && !config.entry_id && (this._entries?.length ?? 0) > 1) {
      // Lista jest z pierwszej przestrzeni, a kolejność wpisów może się zmienić.
      config.entry_id = this._entries![0].entry_id;
    }
    for (const key of ["entry_id", "list", "title"] as const) if (!config[key]) delete config[key];
    if (!config.types?.length) delete config.types;
    this._config = config;
    this.dispatchEvent(new CustomEvent("config-changed", { detail: { config }, bubbles: true, composed: true }));
  }
}

if (!customElements.get("ourmatters-card-editor")) customElements.define("ourmatters-card-editor", OurMattersCardEditor);
