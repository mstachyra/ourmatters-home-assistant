import { LitElement, css, html, nothing, type PropertyValues, type TemplateResult } from "lit";
import { findList, loadHaEditors } from "./editor";
import { strings, type Strings } from "./i18n";
import type {
  BuyResult,
  CardConfig,
  Category,
  Hass,
  Item,
  ItemsResult,
  ListsResult,
  ListType,
  LiveEvent,
  Member,
  Product,
  ProductsResult,
  TaskList,
} from "./types";

const VERSION = "0.5.0";

interface Draft {
  title: string;
  notes: string;
  quantity: string;
  unit: string;
  category_id: string;
  store_id: string;
  due: string;
  priority: number;
  assignee_id: string;
  list_id: string;
  save_product: boolean;
}

interface ProductDraft {
  /** Stan z chwili otwarcia: zapisujemy tylko pola zmienione względem niego. */
  initial: Product;
  name: string;
  category_id: string;
  stock: string;
}

/** Kliknięcia „−”, „+” i koszyka: kolejne żądanie rusza po odpowiedzi na poprzednie i zabiera ich sumę. */
interface Tally {
  waiting: number;
  sent: number;
  /** Wersja produktu przy wysłaniu: gdy przyjdzie nowsza, wysłana zmiana już w niej jest. */
  version: number;
}

const fold = (s: string): string => s.toLowerCase().trim().replace(/\s+/g, " ");

function isOverdue(iso: string | null): boolean {
  if (!iso) return false;
  const d = new Date(iso);
  const allDay = d.getHours() === 0 && d.getMinutes() === 0;
  const end = allDay ? new Date(d.getFullYear(), d.getMonth(), d.getDate() + 1) : d;
  return end.getTime() < Date.now();
}

function toLocalInput(iso: string | null): string {
  if (!iso) return "";
  const d = new Date(iso);
  const p = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}`;
}

const fromLocalInput = (v: string): string | null => (v ? new Date(v).toISOString() : null);

const DEFAULT_ICON: Record<ListType, string> = { shopping: "mdi:cart-outline", todo: "mdi:clipboard-check-outline" };
const ICON_RE = /^mdi:[a-z0-9]+(-[a-z0-9]+)*$/;

const listIcon = (l: { type: ListType; icon: string | null }): string => l.icon || DEFAULT_ICON[l.type];

/** Lista zakupów z włączonymi kategoriami. */
const usesCategories = (l: TaskList): boolean => l.type === "shopping" && l.show_categories !== false;

/** Ikona kategorii w kole. Bez kategorii: szara metka, żeby nie wyglądała jak kategoria „Inne”. */
const categoryIcon = (c: Category | undefined): TemplateResult =>
  html`<span class="cat-icon" aria-hidden="true">${c ? c.icon || "🏷️" : html`<ha-icon icon="mdi:tag-outline"></ha-icon>`}</span>`;

/** Dialog ikony: dla nowej listy (listId pusty) albo zmiana ikony istniejącej. */
interface IconDialog {
  listId?: string;
  type: ListType;
  value: string;
}

let iconPickerReady: Promise<boolean> | undefined;

/** ha-icon-picker jest ładowany przez HA leniwie (z edytorami kart); wymuszamy to przez edytor karty przycisku. */
function ensureIconPicker(): Promise<boolean> {
  if (customElements.get("ha-icon-picker")) return Promise.resolve(true);
  iconPickerReady ??= (async () => {
    await loadHaEditors();
    // Gdy HA nie udostępni wyboru ikony, zostaje pole tekstowe.
    return Promise.race([
      customElements.whenDefined("ha-icon-picker").then(() => true),
      new Promise<boolean>((r) => setTimeout(() => r(!!customElements.get("ha-icon-picker")), 3000)),
    ]);
  })();
  return iconPickerReady;
}

function formatQty(q: number | null, unit: string | null): string {
  if (q === null || q === undefined) return unit ?? "";
  const n = Number.isInteger(q) ? String(q) : q.toLocaleString(undefined, { maximumFractionDigits: 3 });
  return unit ? `${n} ${unit}` : `×${n}`;
}

class OurMattersCard extends LitElement {
  static properties = {
    hass: { attribute: false },
    _config: { state: true },
    _lists: { state: true },
    _canWrite: { state: true },
    _space: { state: true },
    _entryId: { state: true },
    _listId: { state: true },
    _detail: { state: true },
    _editing: { state: true },
    _draft: { state: true },
    _showDone: { state: true },
    _error: { state: true },
    _addingList: { state: true },
    _loaded: { state: true },
    _iconDialog: { state: true },
    _newListIcon: { state: true },
    _newListType: { state: true },
    _hasIconPicker: { state: true },
    _quickCategory: { state: true },
    _pickingCategory: { state: true },
    _pantry: { state: true },
    _products: { state: true },
    _query: { state: true },
    _onlyMissing: { state: true },
    _product: { state: true },
    _tallies: { state: true },
    _notice: { state: true },
  };

  declare hass: Hass;
  declare _config: CardConfig;
  declare _lists: TaskList[];
  declare _canWrite: boolean;
  declare _space: string;
  declare _entryId: string | undefined;
  declare _listId: string | undefined;
  declare _detail: ItemsResult | undefined;
  declare _editing: Item | undefined;
  declare _draft: Draft | undefined;
  declare _showDone: boolean;
  declare _error: string | undefined;
  declare _addingList: boolean;
  declare _loaded: boolean;
  declare _iconDialog: IconDialog | undefined;
  declare _newListIcon: string;
  /** Typ wybrany w formularzu; pusty = pierwszy dostępny. */
  declare _newListType: ListType | undefined;
  declare _hasIconPicker: boolean;
  /** Kategoria w szybkim dodawaniu; pusta = bez kategorii. */
  declare _quickCategory: string;
  /** Dla czego otwarty jest wybór kategorii. */
  declare _pickingCategory: "quick" | "edit" | "product" | undefined;
  /** Otwarty Magazyn bieżącej listy. */
  declare _pantry: boolean;
  declare _products: Product[];
  declare _query: string;
  declare _onlyMissing: boolean;
  declare _product: ProductDraft | undefined;
  declare _tallies: Record<string, Tally>;
  declare _notice: string | undefined;

  private _noticeTimer?: number;
  private _unsub?: () => Promise<void>;
  private _subscribing = false;
  private _refreshTimer?: number;

  constructor() {
    super();
    this._lists = [];
    this._canWrite = false;
    this._space = "";
    this._showDone = false;
    this._addingList = false;
    this._loaded = false;
    this._newListIcon = "";
    this._quickCategory = "";
    this._pantry = false;
    this._products = [];
    this._query = "";
    this._onlyMissing = false;
    this._tallies = {};
    this._hasIconPicker = !!customElements.get("ha-icon-picker");
  }

  // --- API karty Lovelace ---

  static getStubConfig(): Partial<CardConfig> {
    return {};
  }

  static getConfigElement(): HTMLElement {
    return document.createElement("ourmatters-card-editor");
  }

  setConfig(config: CardConfig): void {
    if (config.types && !Array.isArray(config.types)) throw new Error("types: oczekiwano listy, np. [shopping]");
    if (this._config && this._config.entry_id !== config.entry_id) {
      // Inna przestrzeń (edytor karty): dane i zdarzenia poprzedniej nie są już potrzebne.
      this._unsubscribe();
      this._entryId = undefined;
      this._lists = [];
    }
    this._config = { ...config };
    this._showDone = !!config.show_done;
    this._closeList();
    if (this.hass) void this._load();
  }

  getCardSize(): number {
    return this._listId ? 6 : 3;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 4, rows: "auto" };
  }

  private get t(): Strings {
    return strings(this.hass?.language);
  }

  // --- Dane ---

  protected updated(changed: PropertyValues): void {
    if (changed.has("hass") && this.hass && !this._loaded) {
      this._loaded = true;
      void this._load();
    }
  }

  connectedCallback(): void {
    super.connectedCallback();
    if (this.hass && this._loaded) void this._subscribe();
  }

  disconnectedCallback(): void {
    super.disconnectedCallback();
    this._unsubscribe();
  }

  private async _load(): Promise<void> {
    const config = this._config;
    try {
      const res = await this.hass.callWS<ListsResult>({ type: "ourmatters/lists", ...(config.entry_id ? { entry_id: config.entry_id } : {}) });
      // Konfiguracja zmieniła się w trakcie; setConfig wczytuje już nową.
      if (config !== this._config) return;
      this._entryId = res.entry_id;
      this._space = res.space_name;
      this._canWrite = res.can_write;
      this._lists = res.lists;
      this._error = undefined;
      if (config.list && !this._listId) {
        const match = findList(res.lists, config.list);
        if (match) this._listId = match.id;
        else this._error = this.t.listNotFound(config.list);
      }
      if (this._listId) await this._loadItems();
      void this._subscribe();
    } catch (e) {
      if (config !== this._config) return;
      this._error = (e as { message?: string }).message ?? this.t.notConfigured;
    }
  }

  private async _loadItems(): Promise<void> {
    const list_id = this._listId;
    if (!list_id) return;
    try {
      const detail = await this.hass.callWS<ItemsResult>({ type: "ourmatters/items", entry_id: this._entryId, list_id });
      const { products } =
        detail.list.type === "shopping"
          ? await this.hass.callWS<ProductsResult>({ type: "ourmatters/products", entry_id: this._entryId, list_id })
          : { products: [] };
      if (this._listId !== list_id) return;
      this._detail = detail;
      // Odpowiedź na własną zmianę stanu mogła wyprzedzić zdarzenie, z którego korzysta integracja.
      this._products = products.map((p) => {
        const mine = this._products.find((x) => x.id === p.id);
        return mine && mine.version > p.version ? mine : p;
      });
    } catch {
      if (this._listId === list_id) this._closeList();
    }
  }

  private _closeList(): void {
    this._listId = undefined;
    this._detail = undefined;
    this._products = [];
    this._closePantry();
  }

  private _closePantry(): void {
    this._pantry = false;
    this._product = undefined;
    this._query = "";
    this._onlyMissing = false;
  }

  private async _subscribe(): Promise<void> {
    const entry_id = this._entryId;
    if (this._unsub || this._subscribing || !entry_id) return;
    this._subscribing = true;
    try {
      this._unsub = await this.hass.connection.subscribeMessage<LiveEvent>((ev) => this._onEvent(ev), {
        type: "ourmatters/subscribe",
        entry_id,
      });
    } finally {
      this._subscribing = false;
    }
    if (this._entryId !== entry_id) {
      this._unsubscribe();
      void this._subscribe();
    }
  }

  private _unsubscribe(): void {
    void this._unsub?.();
    this._unsub = undefined;
  }

  private _onEvent(_ev: LiveEvent): void {
    // Stan jest w pamięci integracji, więc ponowne pobranie jest tanie; łączymy serię zdarzeń w jedno.
    clearTimeout(this._refreshTimer);
    this._refreshTimer = window.setTimeout(() => void this._refresh(), 150);
  }

  private async _refresh(): Promise<void> {
    const res = await this.hass.callWS<ListsResult>({ type: "ourmatters/lists", entry_id: this._entryId });
    this._lists = res.lists;
    this._canWrite = res.can_write;
    if (this._listId) {
      if (!res.lists.some((l) => l.id === this._listId)) {
        this._closeList();
      } else await this._loadItems();
    }
  }

  private async _ws<T>(msg: Record<string, unknown>): Promise<T | undefined> {
    try {
      const r = await this.hass.callWS<T>({ entry_id: this._entryId, ...msg });
      this._error = undefined;
      return r;
    } catch (e) {
      const err = e as { code?: string; message?: string };
      const named = msg.type === "ourmatters/product/create" || msg.type === "ourmatters/product/update";
      this._error = err.code === "conflict" ? (named ? this.t.productExists : this.t.conflict) : err.message ?? String(e);
      return undefined;
    }
  }

  // --- Akcje ---

  private _open(list: TaskList): void {
    this._closeList();
    this._listId = list.id;
    this._showDone = !!this._config.show_done;
    void this._loadItems();
  }

  private async _toggle(item: Item): Promise<void> {
    if (!this._canWrite || !this._detail) return;
    const status = item.status === "done" ? "open" : "done";
    this._detail = { ...this._detail, items: this._detail.items.map((i) => (i.id === item.id ? { ...i, status } : i)) };
    const r = await this._ws<Item>({ type: "ourmatters/item/update", item_id: item.id, item: { status } });
    if (!r) await this._loadItems();
  }

  private async _quickAdd(e: Event): Promise<void> {
    e.preventDefault();
    const form = e.target as HTMLFormElement;
    const data = new FormData(form);
    const title = String(data.get("title") ?? "").trim();
    if (!title || !this._detail) return;
    const item: Record<string, unknown> = { title };
    if (this._detail.list.type === "shopping") {
      const q = String(data.get("quantity") ?? "").replace(",", ".");
      if (q) item.quantity = Number(q);
      if (data.get("unit")) item.unit = String(data.get("unit"));
      // Wybór zostaje po przejściu na inną listę, a kategoria mogła zniknąć.
      const category = this._quickCategoryOf(this._detail);
      if (category) item.category_id = category.id;
    } else if (data.get("due")) {
      item.due_at = fromLocalInput(String(data.get("due")));
    }
    if (await this._ws({ type: "ourmatters/item/create", list_id: this._detail.list.id, item })) {
      (form.elements.namedItem("title") as HTMLInputElement).value = "";
      const qty = form.elements.namedItem("quantity") as HTMLInputElement | null;
      if (qty) qty.value = "";
      const unit = form.elements.namedItem("unit") as HTMLInputElement | null;
      if (unit) unit.value = "";
      await this._loadItems();
    }
  }

  private _quickCategoryOf(d: ItemsResult): Category | undefined {
    return usesCategories(d.list) ? d.categories.find((c) => c.id === this._quickCategory) : undefined;
  }

  private _pickCategory(id: string): void {
    if (this._pickingCategory === "edit") this._set("category_id", id);
    else if (this._pickingCategory === "product") this._setProduct("category_id", id);
    else this._quickCategory = id;
    this._pickingCategory = undefined;
  }

  private async _clearDone(): Promise<void> {
    const done = this._detail?.items.filter((i) => i.status === "done") ?? [];
    for (const i of done) await this._ws({ type: "ourmatters/item/delete", item_id: i.id });
    await this._loadItems();
  }

  private _edit(item: Item): void {
    this._editing = item;
    this._draft = {
      title: item.title,
      notes: item.notes ?? "",
      quantity: item.quantity?.toString() ?? "",
      unit: item.unit ?? "",
      category_id: item.category_id ?? "",
      store_id: item.store_id ?? "",
      due: toLocalInput(item.due_at),
      priority: item.priority ?? 0,
      assignee_id: item.assignee_id ?? "",
      list_id: item.list_id,
      save_product: false,
    };
  }

  private async _saveEdit(e: Event): Promise<void> {
    e.preventDefault();
    if (!this._editing || !this._draft || !this._detail) return;
    const d = this._draft;
    const item: Record<string, unknown> = { title: d.title.trim(), notes: d.notes.trim() || null };
    if (this._detail.list.type === "shopping") {
      item.quantity = d.quantity ? Number(d.quantity.replace(",", ".")) : null;
      item.unit = d.unit.trim() || null;
      // Ukrytej kategorii nie ruszamy: wróci po włączeniu kategorii na liście.
      if (usesCategories(this._detail.list)) item.category_id = d.category_id || null;
      item.store_id = d.store_id || null;
      if (d.save_product && !this._editing.product_id) item.save_product = true;
    } else {
      item.due_at = fromLocalInput(d.due);
      item.priority = Number(d.priority) || null;
      item.assignee_id = d.assignee_id || null;
    }
    if (d.list_id !== this._editing.list_id) item.list_id = d.list_id;
    if (await this._ws({ type: "ourmatters/item/update", item_id: this._editing.id, item })) {
      this._editing = undefined;
      await this._loadItems();
    }
  }

  private async _deleteEdit(): Promise<void> {
    if (!this._editing) return;
    if (await this._ws({ type: "ourmatters/item/delete", item_id: this._editing.id })) {
      this._editing = undefined;
      await this._loadItems();
    }
  }

  private async _createList(e: Event): Promise<void> {
    e.preventDefault();
    const data = new FormData(e.target as HTMLFormElement);
    const name = String(data.get("name") ?? "").trim();
    if (!name) return;
    const msg: Record<string, unknown> = { type: "ourmatters/list/create", name, list_type: String(data.get("list_type")) };
    if (this._newListIcon) msg.icon = this._newListIcon;
    if (msg.list_type === "shopping" && !data.has("categories")) msg.show_categories = false;
    const created = await this._ws<TaskList>(msg);
    if (created) {
      this._closeNewList();
      await this._refresh();
    }
  }

  private _closeNewList(): void {
    this._addingList = false;
    this._newListIcon = "";
    this._newListType = undefined;
  }

  private async _toggleCategories(list: TaskList): Promise<void> {
    if (await this._ws({ type: "ourmatters/list/update", list_id: list.id, show_categories: !usesCategories(list) })) await this._refresh();
  }

  private _openIconDialog(d: IconDialog): void {
    this._iconDialog = d;
    if (!this._hasIconPicker) void ensureIconPicker().then((ok) => (this._hasIconPicker = ok));
  }

  private async _saveIcon(e: Event): Promise<void> {
    e.preventDefault();
    const d = this._iconDialog;
    if (!d) return;
    const icon = d.value.trim();
    if (icon && !ICON_RE.test(icon)) {
      this._error = this.t.iconInvalid;
      return;
    }
    if (!d.listId) {
      this._newListIcon = icon;
      this._iconDialog = undefined;
      return;
    }
    if (await this._ws({ type: "ourmatters/list/update", list_id: d.listId, icon: icon || null })) {
      this._iconDialog = undefined;
      await this._refresh();
    }
  }

  private _set<K extends keyof Draft>(k: K, v: Draft[K]): void {
    if (this._draft) this._draft = { ...this._draft, [k]: v };
  }

  // --- Magazyn ---

  private _notify(message: string | undefined): void {
    clearTimeout(this._noticeTimer);
    this._notice = message;
    if (message) this._noticeTimer = window.setTimeout(() => (this._notice = undefined), 6000);
  }

  private _keepProduct(product: Product): void {
    const old = this._products.find((p) => p.id === product.id);
    if (!old || old.version > product.version) return;
    this._products = this._products.map((p) => (p.id === product.id ? product : p));
  }

  /** Stan razem ze zmianami, na które jeszcze nie ma odpowiedzi. */
  private _stockOf(p: Product): number {
    const t = this._tallies[p.id];
    return Math.max(0, p.stock + (t ? t.waiting + (t.version === p.version ? t.sent : 0) : 0));
  }

  private async _tally(key: string, n: number, version: () => number, send: (n: number) => Promise<boolean>): Promise<void> {
    const running = this._tallies[key];
    const set = (t: Tally) => (this._tallies = { ...this._tallies, [key]: t });
    if (running) {
      set({ ...running, waiting: running.waiting + n });
      return;
    }
    set({ waiting: n, sent: 0, version: 0 });
    while (this._tallies[key].waiting) {
      const batch = this._tallies[key].waiting;
      set({ waiting: 0, sent: batch, version: version() });
      if (!(await send(batch))) break;
    }
    const { [key]: _, ...rest } = this._tallies;
    this._tallies = rest;
  }

  private _adjust(p: Product, delta: number): void {
    void this._tally(
      p.id,
      delta,
      () => this._products.find((x) => x.id === p.id)?.version ?? p.version,
      async (n) => {
        const saved = await this._ws<Product>({ type: "ourmatters/product/stock", product_id: p.id, delta: n });
        if (saved) this._keepProduct(saved);
        return !!saved;
      },
    );
  }

  private _buy(p: Product): void {
    void this._tally(
      `buy:${p.id}`,
      1,
      () => p.version,
      async (count) => {
        const r = await this._ws<BuyResult>({ type: "ourmatters/product/buy", product_id: p.id, count });
        if (!r) return false;
        this._notify(r.changed ? undefined : this.t.alreadyOnList(r.item.title, formatQty(r.item.quantity, r.item.unit)));
        if (r.changed && this._detail?.list.id === r.item.list_id) {
          const others = this._detail.items.filter((i) => i.id !== r.item.id);
          this._detail = { ...this._detail, items: [...others, r.item] };
        }
        return r.changed;
      },
    );
  }

  private async _addProduct(e: Event): Promise<void> {
    e.preventDefault();
    const d = this._detail;
    const name = this._query.trim();
    if (!d || !name || this._products.some((p) => fold(p.name) === fold(name))) return;
    // Bez wybranej kategorii: taka, jaką ma już pozycja o tej nazwie na liście.
    const listed = usesCategories(d.list) ? d.items.find((i) => i.status === "open" && fold(i.title) === fold(name))?.category_id : null;
    const category_id = this._quickCategoryOf(d)?.id ?? listed ?? null;
    if (await this._ws({ type: "ourmatters/product/create", list_id: d.list.id, name, category_id })) {
      this._query = "";
      await this._loadItems();
    }
  }

  private _openProduct(p: Product): void {
    const stock = this._stockOf(p);
    this._product = { initial: { ...p, stock }, name: p.name, category_id: p.category_id ?? "", stock: String(stock) };
  }

  private _setProduct<K extends keyof ProductDraft>(k: K, v: ProductDraft[K]): void {
    if (this._product) this._product = { ...this._product, [k]: v };
  }

  private async _saveProduct(e: Event): Promise<void> {
    e.preventDefault();
    const d = this._product;
    if (!d) return;
    const changes: Record<string, unknown> = {};
    if (d.name.trim() !== d.initial.name) changes.name = d.name.trim();
    if (d.category_id !== (d.initial.category_id ?? "")) changes.category_id = d.category_id || null;
    const product_id = d.initial.id;
    if (Object.keys(changes).length) {
      const saved = await this._ws<Product>({ type: "ourmatters/product/update", product_id, ...changes });
      if (!saved) return;
      this._keepProduct(saved);
    }
    if (Number(d.stock) !== d.initial.stock) {
      const saved = await this._ws<Product>({ type: "ourmatters/product/stock", product_id, set: Number(d.stock) });
      if (!saved) return;
      this._keepProduct(saved);
    }
    this._product = undefined;
  }

  private async _deleteProduct(): Promise<void> {
    const p = this._product?.initial;
    if (!p || !confirm(this.t.deleteProduct(p.name))) return;
    if (await this._ws({ type: "ourmatters/product/delete", product_id: p.id })) {
      this._product = undefined;
      this._products = this._products.filter((x) => x.id !== p.id);
    }
  }

  // --- Widoki ---

  protected render(): TemplateResult {
    const pantry = this._pantry && !!this._detail;
    const title = pantry ? `${this.t.pantry} · ${this._detail!.list.name}` : this._config?.title ?? (this._listId && this._detail ? this._detail.list.name : this._space || "OurMatters");
    const current = this._listId ? this._lists.find((l) => l.id === this._listId) : undefined;
    return html`
      <ha-card>
        <div class="head">
          ${pantry
            ? html`<button class="icon-btn" @click=${this._closePantry} title=${this.t.backToList} aria-label=${this.t.backToList}>‹</button>`
            : this._listId && !this._config.list
              ? html`<button class="icon-btn" @click=${this._closeList} title=${this.t.back} aria-label=${this.t.back}>‹</button>`
              : nothing}
          ${current && !pantry
            ? this._canWrite
              ? html`<button
                  class="icon-btn list-icon"
                  title=${this.t.changeIcon}
                  @click=${() => this._openIconDialog({ listId: current.id, type: current.type, value: current.icon ?? "" })}
                >
                  <ha-icon icon=${listIcon(current)}></ha-icon>
                </button>`
              : html`<ha-icon class="list-icon" icon=${listIcon(current)}></ha-icon>`
            : nothing}
          <div class="title">${title}</div>
          ${current && current.type === "shopping" && !pantry
            ? html`<button class="icon-btn list-icon" title=${this.t.pantry} aria-label=${this.t.pantry} @click=${() => (this._pantry = true)}>
                <ha-icon icon="mdi:package-variant-closed"></ha-icon>
              </button>`
            : nothing}
          ${current && current.type === "shopping" && this._canWrite && !pantry
            ? html`<button
                class="icon-btn list-icon"
                title=${usesCategories(current) ? this.t.hideCategories : this.t.showCategories}
                aria-label=${usesCategories(current) ? this.t.hideCategories : this.t.showCategories}
                @click=${() => this._toggleCategories(current)}
              >
                <ha-icon icon=${usesCategories(current) ? "mdi:format-list-group" : "mdi:format-list-bulleted"}></ha-icon>
              </button>`
            : nothing}
          ${!this._canWrite && this._loaded && this._entryId ? html`<span class="badge">${this.t.readOnly}</span>` : nothing}
        </div>
        ${this._error ? html`<div class="error" @click=${() => (this._error = undefined)}>${this._error}</div>` : nothing}
        ${this._notice ? html`<div class="notice" role="status" @click=${() => this._notify(undefined)}>${this._notice}</div>` : nothing}
        ${pantry ? this._renderPantry(this._detail!) : this._listId ? this._renderList() : this._renderOverview()}
        ${this._editing ? this._renderEditor() : nothing}
        ${this._product && this._detail ? this._renderProductEditor(this._product, this._detail) : nothing}
        ${this._pickingCategory && this._detail ? this._renderCategoryDialog(this._detail) : nothing}
        ${this._iconDialog ? this._renderIconDialog(this._iconDialog) : nothing}
      </ha-card>
    `;
  }

  private _renderOverview(): TemplateResult {
    const types = this._config?.types?.length ? this._config.types : (["shopping", "todo"] as ListType[]);
    const lists = this._lists.filter((l) => types.includes(l.type));
    if (!this._entryId && !this._error) return html`<div class="muted pad">${this.t.loading}</div>`;
    return html`
      <div class="tiles">
        ${lists.map(
          (l) => html`
            <button class="tile" @click=${() => this._open(l)}>
              <ha-icon icon=${listIcon(l)}></ha-icon>
              <span class="tile-name">${l.name}</span>
              <span class="tile-meta">${l.open_count === 0 ? this.t.allDone : l.type === "shopping" ? this.t.toBuy(l.open_count) : this.t.openTasks(l.open_count)}</span>
            </button>
          `,
        )}
        ${this._canWrite
          ? this._addingList
            ? html`
                <form class="tile new-list" @submit=${this._createList}>
                  <div class="row name-row">
                    <button
                      type="button"
                      class="icon-btn list-icon"
                      title=${this.t.chooseIcon}
                      @click=${() => this._openIconDialog({ type: this._newListType ?? types[0], value: this._newListIcon })}
                    >
                      <ha-icon icon=${this._newListIcon || "mdi:shape-outline"}></ha-icon>
                    </button>
                    <input class="grow" name="name" placeholder=${this.t.listName} required />
                  </div>
                  <select
                    name="list_type"
                    @change=${(e: Event) => (this._newListType = (e.target as HTMLSelectElement).value as ListType)}
                  >
                    ${types.map((t) => html`<option value=${t}>${t === "shopping" ? this.t.shopping : this.t.todo}</option>`)}
                  </select>
                  ${(this._newListType ?? types[0]) === "shopping"
                    ? html`<label class="check-row"><input type="checkbox" name="categories" checked />${this.t.groupByCategory}</label>`
                    : nothing}
                  <div class="row">
                    <button class="btn primary" type="submit">${this.t.create}</button>
                    <button class="btn" type="button" @click=${this._closeNewList}>${this.t.cancel}</button>
                  </div>
                </form>
              `
            : html`<button class="tile add" @click=${() => (this._addingList = true)}>+ ${this.t.newList}</button>`
          : nothing}
      </div>
    `;
  }

  private _renderList(): TemplateResult {
    const d = this._detail;
    if (!d) return html`<div class="muted pad">${this.t.loading}</div>`;
    const open = d.items.filter((i) => i.status === "open");
    const done = d.items.filter((i) => i.status === "done").sort((a, b) => (b.completed_at ?? "").localeCompare(a.completed_at ?? ""));
    let groups: { key: string; title: string; items: Item[]; cls?: string; icon?: TemplateResult }[];
    if (d.list.type === "shopping" && !usesCategories(d.list)) {
      groups = open.length ? [{ key: "open", title: "", items: open }] : [];
    } else if (d.list.type === "shopping") {
      const cats = [...d.categories].sort((a, b) => a.sort_order - b.sort_order);
      groups = cats
        .map((c) => ({ key: c.id, title: c.name, icon: categoryIcon(c), items: open.filter((i) => i.category_id === c.id) }))
        .concat([{ key: "none", title: this.t.noCategory, icon: categoryIcon(undefined), items: open.filter((i) => !i.category_id || !cats.some((c) => c.id === i.category_id)) }])
        .filter((g) => g.items.length);
    } else {
      const sorted = [...open].sort((a, b) => {
        if (a.due_at && b.due_at) return a.due_at.localeCompare(b.due_at) || (b.priority ?? 0) - (a.priority ?? 0);
        if (a.due_at) return -1;
        if (b.due_at) return 1;
        return (b.priority ?? 0) - (a.priority ?? 0) || a.position - b.position;
      });
      const overdue = sorted.filter((i) => isOverdue(i.due_at));
      const rest = sorted.filter((i) => !isOverdue(i.due_at));
      groups = [
        { key: "overdue", title: this.t.overdue, items: overdue, cls: "overdue" },
        { key: "rest", title: overdue.length ? this.t.others : "", items: rest },
      ].filter((g) => g.items.length);
    }
    return html`
      ${this._canWrite ? this._renderQuickAdd(d) : nothing}
      ${groups.length === 0 && done.length === 0
        ? html`<div class="muted pad center">${d.list.type === "shopping" ? this.t.emptyShopping : this.t.emptyTodo}</div>`
        : nothing}
      ${groups.map(
        (g) => html`
          ${g.title ? html`<div class="group ${g.cls ?? ""}">${g.icon ?? nothing}${g.title}</div>` : nothing}
          <ul>
            ${g.items.map((i) => this._renderItem(i, d))}
          </ul>
        `,
      )}
      ${done.length
        ? html`
            <div class="done-head">
              <button class="link" @click=${() => (this._showDone = !this._showDone)}>
                ${this._showDone ? "▾" : "▸"} ${d.list.type === "shopping" ? this.t.bought : this.t.done} (${done.length})
              </button>
              ${this._canWrite ? html`<button class="link" @click=${this._clearDone}>${this.t.delete}</button>` : nothing}
            </div>
            ${this._showDone ? html`<ul>${done.map((i) => this._renderItem(i, d))}</ul>` : nothing}
          `
        : nothing}
    `;
  }

  private _renderPantry(d: ItemsResult): TemplateResult {
    const needle = fold(this._query);
    const shown = this._products
      .filter((p) => fold(p.name).includes(needle) && !(this._onlyMissing && p.stock))
      .sort((a, b) => a.name.localeCompare(b.name, this.hass.language));
    const cats = usesCategories(d.list) ? [...d.categories].sort((a, b) => a.sort_order - b.sort_order) : [];
    const groups = [
      ...cats.map((c) => ({ title: c.name, icon: categoryIcon(c), products: shown.filter((p) => p.category_id === c.id) })),
      {
        title: usesCategories(d.list) ? this.t.noCategory : "",
        icon: categoryIcon(undefined),
        products: shown.filter((p) => !cats.some((c) => c.id === p.category_id)),
      },
    ].filter((g) => g.products.length);
    const category = this._quickCategoryOf(d);
    const label = `${this.t.category}: ${category?.name ?? this.t.none}`;
    const exists = this._products.some((p) => fold(p.name) === needle);
    const hint = this._canWrite ? this.t.searchOrAdd : this.t.search;
    return html`
      <form class="quick" @submit=${this._addProduct}>
        ${this._canWrite && usesCategories(d.list)
          ? html`<button type="button" class="cat-btn" title=${label} aria-label=${label} @click=${() => (this._pickingCategory = "quick")}>
              ${categoryIcon(category)}
            </button>`
          : nothing}
        <input
          class="grow"
          maxlength="300"
          placeholder=${hint}
          aria-label=${hint}
          autocomplete="off"
          .value=${this._query}
          @input=${(e: Event) => (this._query = (e.target as HTMLInputElement).value)}
        />
        ${this._canWrite
          ? html`<button class="btn primary" type="submit" ?disabled=${!needle || exists} title=${exists ? this.t.productExists : ""}>${this.t.add}</button>`
          : nothing}
      </form>
      ${this._products.length
        ? html`<div class="filter" role="group">
            ${[false, true].map(
              (only) => html`<button class="btn ${this._onlyMissing === only ? "on" : ""}" aria-pressed=${this._onlyMissing === only} @click=${() => (this._onlyMissing = only)}>
                ${only ? this.t.missing(this._products.filter((p) => !p.stock).length) : this.t.all(this._products.length)}
              </button>`,
            )}
          </div>`
        : html`<div class="muted pad center">${this.t.emptyPantry}</div>`}
      ${this._products.length && !groups.length
        ? html`<div class="muted pad center">${needle ? this.t.noProduct : this.t.nothingMissing}</div>`
        : nothing}
      ${groups.map(
        (g) => html`
          ${g.title ? html`<div class="group">${g.icon}${g.title}</div>` : nothing}
          <ul>
            ${g.products.map((p) => this._renderProduct(p, d))}
          </ul>
        `,
      )}
    `;
  }

  private _renderProduct(p: Product, d: ItemsResult): TemplateResult {
    const stock = this._stockOf(p);
    const listed = d.items.find((i) => i.product_id === p.id && i.status === "open");
    return html`
      <li class="product ${stock ? "" : "missing"}">
        <button class="main" @click=${() => this._openProduct(p)}>
          <span class="item-title">${p.name}</span>
          ${listed ? html`<span class="on-list">${this.t.onList(formatQty(listed.quantity, listed.unit) || "×1")}</span>` : nothing}
        </button>
        ${this._canWrite
          ? html`<button class="step" ?disabled=${stock === 0} title=${this.t.used(p.name)} aria-label=${this.t.used(p.name)} @click=${() => this._adjust(p, -1)}>−</button>`
          : nothing}
        <output title=${this.t.stock}>${stock}</output>
        ${this._canWrite
          ? html`
              <button class="step" title=${this.t.put(p.name)} aria-label=${this.t.put(p.name)} @click=${() => this._adjust(p, 1)}>+</button>
              <button class="step cart" title=${this.t.buy(p.name)} aria-label=${this.t.buy(p.name)} @click=${() => this._buy(p)}>
                <ha-icon icon="mdi:cart-plus"></ha-icon>
              </button>
            `
          : nothing}
      </li>
    `;
  }

  private _renderProductEditor(f: ProductDraft, d: ItemsResult): TemplateResult {
    const category = d.categories.find((c) => c.id === f.category_id);
    const close = () => (this._product = undefined);
    return html`
      <div class="backdrop" @click=${(e: Event) => e.target === e.currentTarget && close()}>
        <form class="dialog" @submit=${this._saveProduct}>
          <div class="dialog-head">
            <span>${this.t.product}</span>
            <button type="button" class="icon-btn" aria-label=${this.t.cancel} @click=${close}>✕</button>
          </div>
          <fieldset ?disabled=${!this._canWrite}>
            <label
              >${this.t.name}<input
                required
                maxlength="300"
                pattern=".*\\S.*"
                .value=${f.name}
                @input=${(e: Event) => this._setProduct("name", (e.target as HTMLInputElement).value)}
            /></label>
            <div class="grid">
              ${usesCategories(d.list)
                ? html`<label
                    >${this.t.category}
                    <button type="button" class="cat-field" @click=${() => (this._pickingCategory = "product")}>
                      ${categoryIcon(category)}<span>${category?.name ?? this.t.noCategory}</span>
                    </button>
                  </label>`
                : nothing}
              <label
                >${this.t.stock}<input
                  required
                  type="number"
                  min="0"
                  max="1000000"
                  step="1"
                  .value=${f.stock}
                  @input=${(e: Event) => this._setProduct("stock", (e.target as HTMLInputElement).value)}
              /></label>
            </div>
          </fieldset>
          ${this._canWrite
            ? html`<div class="row">
                <button class="btn primary" type="submit">${this.t.save}</button>
                <span class="grow"></span>
                <button class="btn danger" type="button" @click=${this._deleteProduct}>${this.t.delete}</button>
              </div>`
            : nothing}
        </form>
      </div>
    `;
  }

  private _renderQuickAdd(d: ItemsResult): TemplateResult {
    const category = this._quickCategoryOf(d);
    const label = `${this.t.category}: ${category?.name ?? this.t.none}`;
    return html`
      <form class="quick" @submit=${this._quickAdd}>
        ${usesCategories(d.list)
          ? html`<button type="button" class="cat-btn" title=${label} aria-label=${label} @click=${() => (this._pickingCategory = "quick")}>
              ${categoryIcon(category)}
            </button>`
          : nothing}
        <input class="grow" name="title" placeholder=${d.list.type === "shopping" ? this.t.addProduct : this.t.addTask} autocomplete="off" />
        ${d.list.type === "shopping"
          ? html`
              <input class="qty" name="quantity" inputmode="decimal" placeholder=${this.t.qty} />
              <input class="unit" name="unit" placeholder=${this.t.unit} />
            `
          : html`<input name="due" type="datetime-local" />`}
        <button class="btn primary" type="submit">${this.t.add}</button>
      </form>
    `;
  }

  private _renderItem(i: Item, d: ItemsResult): TemplateResult {
    const done = i.status === "done";
    const who = i.assignee_id ? d.members.find((m: Member) => m.user_id === i.assignee_id) : undefined;
    return html`
      <li class=${done ? "done" : ""}>
        <button class="check ${done ? "on" : ""}" ?disabled=${!this._canWrite} @click=${() => this._toggle(i)} aria-label=${i.title}></button>
        <button class="main" @click=${() => this._edit(i)}>
          <span class="item-title">${i.title}</span>
          <span class="meta">
            ${i.product_id ? html`<ha-icon class="linked" icon="mdi:package-variant-closed" title=${this.t.linked}></ha-icon>` : nothing}
            ${d.list.type === "shopping" && (i.quantity !== null || i.unit) ? html`<span class="qty-label">${formatQty(i.quantity, i.unit)}</span>` : nothing}
            ${d.list.type === "todo" && i.due_at ? html`<span class=${!done && isOverdue(i.due_at) ? "late" : ""}>${this._fmtDue(i.due_at)}</span>` : nothing}
            ${d.list.type === "todo" && i.priority ? html`<span class="prio p${i.priority}">${"!".repeat(i.priority)}</span>` : nothing}
            ${who ? html`<span class="who">${who.display_name}</span>` : nothing}
          </span>
        </button>
      </li>
    `;
  }

  private _fmtDue(iso: string): string {
    const d = new Date(iso);
    const day = (x: Date) => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime();
    const diff = Math.round((day(d) - day(new Date())) / 86_400_000);
    const allDay = d.getHours() === 0 && d.getMinutes() === 0;
    const time = allDay ? "" : ` ${d.toLocaleTimeString(this.hass.language, { hour: "2-digit", minute: "2-digit" })}`;
    if (diff === 0) return this.t.today + time;
    if (diff === 1) return this.t.tomorrow + time;
    if (diff === -1) return this.t.yesterday + time;
    return d.toLocaleDateString(this.hass.language, { day: "numeric", month: "short" }) + time;
  }

  private _renderIconDialog(d: IconDialog): TemplateResult {
    const set = (v: string) => (this._iconDialog = { ...d, value: v ?? "" });
    return html`
      <div class="backdrop" @click=${(e: Event) => e.target === e.currentTarget && (this._iconDialog = undefined)}>
        <form class="dialog" @submit=${this._saveIcon}>
          <div class="dialog-head">
            <span>${this.t.listIcon}</span>
            <button type="button" class="icon-btn" @click=${() => (this._iconDialog = undefined)}>✕</button>
          </div>
          ${this._hasIconPicker
            ? html`<ha-icon-picker
                .hass=${this.hass}
                .value=${d.value}
                .placeholder=${DEFAULT_ICON[d.type]}
                .label=${this.t.icon}
                @value-changed=${(e: CustomEvent<{ value: string }>) => set(e.detail.value)}
              ></ha-icon-picker>`
            : html`<label
                >${this.t.icon}
                <div class="row">
                  <ha-icon icon=${d.value && ICON_RE.test(d.value) ? d.value : DEFAULT_ICON[d.type]}></ha-icon>
                  <input
                    class="grow"
                    .value=${d.value}
                    placeholder=${DEFAULT_ICON[d.type]}
                    @input=${(e: Event) => set((e.target as HTMLInputElement).value)}
                  />
                </div>
              </label>`}
          <div class="row">
            <button class="btn primary" type="submit">${this.t.save}</button>
            <span class="grow"></span>
            <button class="btn" type="button" @click=${() => set("")}>${this.t.defaultIcon}</button>
          </div>
        </form>
      </div>
    `;
  }

  private _renderCategoryDialog(d: ItemsResult): TemplateResult {
    const value = { edit: this._draft?.category_id, product: this._product?.category_id, quick: this._quickCategory }[this._pickingCategory ?? "quick"];
    const selected = d.categories.find((c) => c.id === value);
    const close = () => (this._pickingCategory = undefined);
    return html`
      <div class="backdrop" @click=${(e: Event) => e.target === e.currentTarget && close()}>
        <div class="dialog" role="dialog" aria-label=${this.t.category}>
          <div class="dialog-head">
            <span>${this.t.category}</span>
            <button type="button" class="icon-btn" aria-label=${this.t.cancel} @click=${close}>✕</button>
          </div>
          <div class="cat-list" role="listbox" aria-label=${this.t.category}>
            ${[undefined, ...d.categories].map(
              (c) => html`<button type="button" class="cat-row" role="option" aria-selected=${c === selected} @click=${() => this._pickCategory(c?.id ?? "")}>
                ${categoryIcon(c)}<span class="grow">${c?.name ?? this.t.noCategory}</span>
                <span class="check ${c === selected ? "on" : ""}"></span>
              </button>`,
            )}
          </div>
        </div>
      </div>
    `;
  }

  private _renderEditor(): TemplateResult {
    const d = this._detail!;
    const f = this._draft!;
    const ro = !this._canWrite;
    const category = d.categories.find((c) => c.id === f.category_id);
    const sameType = this._lists.filter((l) => l.type === d.list.type);
    const input = (k: keyof Draft) => (e: Event) => this._set(k, (e.target as HTMLInputElement).value as never);
    return html`
      <div class="backdrop" @click=${(e: Event) => e.target === e.currentTarget && (this._editing = undefined)}>
        <form class="dialog" @submit=${this._saveEdit}>
          <div class="dialog-head">
            <span>${this.t.edit}</span>
            <button type="button" class="icon-btn" @click=${() => (this._editing = undefined)}>✕</button>
          </div>
          <fieldset ?disabled=${ro}>
            <label>${this.t.name}<input required .value=${f.title} @input=${input("title")} /></label>
            ${d.list.type === "shopping"
              ? html`
                  <div class="grid">
                    <label>${this.t.qty}<input inputmode="decimal" .value=${f.quantity} @input=${input("quantity")} /></label>
                    <label>${this.t.unit}<input .value=${f.unit} @input=${input("unit")} /></label>
                  </div>
                  <div class="grid">
                    ${usesCategories(d.list)
                      ? html`<label
                          >${this.t.category}
                          <button type="button" class="cat-field" @click=${() => (this._pickingCategory = "edit")}>
                            ${categoryIcon(category)}<span>${category?.name ?? this.t.noCategory}</span>
                          </button>
                        </label>`
                      : nothing}
                    <label
                      >${this.t.store}
                      <select @change=${input("store_id")}>
                        <option value="" ?selected=${!f.store_id}>—</option>
                        ${d.stores.map((c) => html`<option value=${c.id} ?selected=${c.id === f.store_id}>${c.name}</option>`)}
                      </select>
                    </label>
                  </div>
                  ${this._editing?.product_id
                    ? html`<div class="muted small">${this.t.linked}</div>`
                    : html`<label class="check-row"
                        ><input
                          type="checkbox"
                          .checked=${f.save_product}
                          @change=${(e: Event) => this._set("save_product", (e.target as HTMLInputElement).checked)}
                        />${this.t.saveAsProduct}</label
                      >`}
                `
              : html`
                  <label>${this.t.due}<input type="datetime-local" .value=${f.due} @input=${input("due")} /></label>
                  <div class="grid">
                    <label
                      >${this.t.priority}
                      <select @change=${(e: Event) => this._set("priority", Number((e.target as HTMLSelectElement).value))}>
                        ${this.t.priorities.map((p, idx) => html`<option value=${idx} ?selected=${idx === f.priority}>${p}</option>`)}
                      </select>
                    </label>
                    <label
                      >${this.t.person}
                      <select @change=${input("assignee_id")}>
                        <option value="" ?selected=${!f.assignee_id}>—</option>
                        ${d.members.map((m) => html`<option value=${m.user_id} ?selected=${m.user_id === f.assignee_id}>${m.display_name}</option>`)}
                      </select>
                    </label>
                  </div>
                `}
            <label>${this.t.notes}<textarea rows="3" .value=${f.notes} @input=${input("notes")}></textarea></label>
            ${sameType.length > 1
              ? html`<label
                  >${this.t.list}
                  <select @change=${input("list_id")}>
                    ${sameType.map((l) => html`<option value=${l.id} ?selected=${l.id === f.list_id}>${l.name}</option>`)}
                  </select>
                </label>`
              : nothing}
          </fieldset>
          ${ro
            ? nothing
            : html`<div class="row">
                <button class="btn primary" type="submit">${this.t.save}</button>
                <span class="grow"></span>
                <button class="btn danger" type="button" @click=${this._deleteEdit}>${this.t.delete}</button>
              </div>`}
        </form>
      </div>
    `;
  }

  static styles = css`
    :host {
      --om-accent: var(--primary-color);
      --om-muted: var(--secondary-text-color);
      --om-line: var(--divider-color, rgba(127, 127, 127, 0.25));
      --om-surface: var(--secondary-background-color, rgba(127, 127, 127, 0.08));
    }
    ha-card {
      padding: 12px 0 8px;
      overflow: hidden;
      position: relative;
    }
    .head {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 0 16px 8px;
    }
    .title {
      font-size: 20px;
      font-weight: 500;
      flex: 1;
      min-width: 0;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .badge {
      font-size: 11px;
      color: var(--om-muted);
      border: 1px solid var(--om-line);
      border-radius: 99px;
      padding: 1px 8px;
    }
    .error {
      margin: 0 16px 8px;
      padding: 8px 10px;
      border-radius: 8px;
      color: var(--error-color);
      background: color-mix(in srgb, var(--error-color) 12%, transparent);
      font-size: 14px;
      cursor: pointer;
    }
    /* Nad treścią, żeby wiersze nie uciekały spod palca przy kolejnych dotknięciach. */
    .notice {
      position: fixed;
      left: 50%;
      bottom: 24px;
      transform: translateX(-50%);
      z-index: 10;
      width: max-content;
      max-width: calc(100vw - 32px);
      box-sizing: border-box;
      padding: 10px 14px;
      border-radius: 8px;
      color: var(--card-background-color, #fff);
      background: var(--primary-text-color);
      box-shadow: 0 4px 16px rgba(0, 0, 0, 0.3);
      font-size: 14px;
      cursor: pointer;
    }
    .small {
      font-size: 13px;
    }
    .filter {
      display: flex;
      gap: 6px;
      padding: 0 16px 4px;
    }
    .filter .btn {
      padding: 4px 10px;
      font-size: 13px;
      color: var(--om-muted);
    }
    .filter .btn.on {
      background: var(--om-surface);
      color: var(--primary-text-color);
      border-color: var(--om-accent);
    }
    .btn:disabled {
      opacity: 0.5;
      cursor: default;
    }
    .product {
      padding: 0 12px 0 8px;
    }
    .product .main {
      padding-right: 8px;
    }
    .product output {
      min-width: 28px;
      text-align: center;
      font-weight: 500;
      font-variant-numeric: tabular-nums;
    }
    .product.missing output {
      color: var(--error-color);
    }
    .on-list {
      font-size: 13px;
      color: var(--om-muted);
    }
    .step {
      flex: none;
      display: grid;
      place-items: center;
      width: 36px;
      height: 36px;
      padding: 0;
      border: 1px solid var(--om-line);
      border-radius: 50%;
      background: transparent;
      font-size: 18px;
      line-height: 1;
      cursor: pointer;
    }
    .step:disabled {
      opacity: 0.4;
      cursor: default;
    }
    .step.cart {
      margin-left: 4px;
      border-color: transparent;
      color: var(--om-accent);
      --mdc-icon-size: 22px;
    }
    .linked {
      --mdc-icon-size: 16px;
    }
    .muted {
      color: var(--om-muted);
    }
    .pad {
      padding: 12px 16px;
    }
    .center {
      text-align: center;
    }
    button {
      font: inherit;
      color: inherit;
    }
    input,
    select,
    textarea {
      font: inherit;
      color: var(--primary-text-color);
      background: var(--card-background-color);
      border: 1px solid var(--om-line);
      border-radius: 8px;
      padding: 7px 9px;
      min-width: 0;
      box-sizing: border-box;
    }
    .btn {
      border: 1px solid var(--om-line);
      background: transparent;
      border-radius: 8px;
      padding: 7px 12px;
      cursor: pointer;
      font-weight: 500;
      white-space: nowrap;
    }
    .btn.primary {
      background: var(--om-accent);
      color: var(--text-primary-color, #fff);
      border-color: transparent;
    }
    .btn.danger {
      color: var(--error-color);
    }
    .icon-btn {
      border: 0;
      background: none;
      cursor: pointer;
      font-size: 22px;
      line-height: 1;
      padding: 2px 6px;
      color: var(--om-muted);
    }
    .link {
      border: 0;
      background: none;
      cursor: pointer;
      color: var(--om-muted);
      padding: 4px 0;
    }
    .row {
      display: flex;
      gap: 8px;
      align-items: center;
    }
    .grow {
      flex: 1;
    }
    .tiles {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
      gap: 8px;
      padding: 0 16px 8px;
    }
    .tile {
      display: flex;
      flex-direction: column;
      gap: 4px;
      align-items: flex-start;
      text-align: left;
      padding: 12px;
      min-height: 84px;
      border: 1px solid var(--om-line);
      border-radius: 12px;
      background: var(--om-surface);
      cursor: pointer;
    }
    .tile ha-icon,
    .list-icon,
    .list-icon ha-icon {
      color: var(--om-accent);
    }
    .icon-btn.list-icon {
      display: grid;
      place-items: center;
      padding: 4px;
      border-radius: 8px;
    }
    .icon-btn.list-icon:hover {
      background: var(--om-surface);
    }
    .name-row {
      width: 100%;
      gap: 4px;
    }
    .name-row input {
      min-width: 0;
    }
    .tile-name {
      font-weight: 500;
      margin-top: auto;
    }
    .tile-meta {
      font-size: 12px;
      color: var(--om-muted);
    }
    .tile.add {
      align-items: center;
      justify-content: center;
      color: var(--om-muted);
      border-style: dashed;
      background: transparent;
    }
    .new-list {
      cursor: default;
      gap: 6px;
    }
    .new-list input,
    .new-list select {
      width: 100%;
    }
    label.check-row {
      display: flex;
      flex-direction: row;
      align-items: center;
      gap: 6px;
      font-size: 13px;
      cursor: pointer;
    }
    .new-list .check-row input {
      flex: none;
      width: auto;
    }
    .quick {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      padding: 0 16px 8px;
    }
    .quick .grow {
      flex: 1 1 160px;
    }
    .quick .qty {
      width: 64px;
    }
    .quick .unit {
      width: 56px;
    }
    .group {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 10px 16px 2px;
      font-size: 12px;
      font-weight: 500;
      letter-spacing: 0.04em;
      text-transform: uppercase;
      color: var(--om-muted);
    }
    .group .cat-icon {
      width: 24px;
      height: 24px;
      font-size: 14px;
      --mdc-icon-size: 14px;
    }
    .cat-icon {
      flex: none;
      display: inline-grid;
      place-items: center;
      width: 32px;
      height: 32px;
      border-radius: 50%;
      background: var(--om-surface);
      color: var(--om-muted);
      font-family: "Apple Color Emoji", "Segoe UI Emoji", "Noto Color Emoji", sans-serif;
      font-size: 17px;
      line-height: 1;
      letter-spacing: 0;
      --mdc-icon-size: 18px;
    }
    .cat-btn {
      flex: none;
      display: grid;
      place-items: center;
      width: 36px;
      height: 36px;
      padding: 0;
      border: 1px solid var(--om-line);
      border-radius: 50%;
      background: var(--om-surface);
      cursor: pointer;
    }
    .cat-btn .cat-icon {
      background: none;
    }
    .cat-field {
      display: flex;
      align-items: center;
      gap: 6px;
      height: 36px;
      padding: 0 8px 0 4px;
      min-width: 0;
      text-align: left;
      color: var(--primary-text-color);
      background: var(--card-background-color);
      border: 1px solid var(--om-line);
      border-radius: 8px;
      cursor: pointer;
    }
    .cat-field .cat-icon {
      width: 26px;
      height: 26px;
      font-size: 15px;
    }
    .cat-field > span:last-child {
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .cat-list {
      max-height: 60vh;
      overflow: auto;
    }
    .cat-row {
      display: flex;
      align-items: center;
      gap: 10px;
      width: 100%;
      padding: 7px 4px;
      border: 0;
      border-top: 1px solid var(--om-line);
      background: none;
      text-align: left;
      cursor: pointer;
    }
    .cat-row:first-child {
      border-top: 0;
    }
    .cat-row:hover {
      background: var(--om-surface);
    }
    .group.overdue {
      color: var(--error-color);
    }
    ul {
      list-style: none;
      margin: 0;
      padding: 0;
    }
    li {
      display: flex;
      align-items: center;
      gap: 4px;
      padding-left: 16px;
      border-top: 1px solid var(--om-line);
    }
    ul li:first-child {
      border-top: 0;
    }
    .check {
      flex: none;
      width: 20px;
      height: 20px;
      border-radius: 50%;
      border: 2px solid var(--om-muted);
      background: transparent;
      cursor: pointer;
      padding: 0;
    }
    .check.on {
      background: var(--om-accent);
      border-color: var(--om-accent);
    }
    .check:disabled {
      cursor: default;
      opacity: 0.6;
    }
    .main {
      flex: 1;
      min-width: 0;
      display: flex;
      flex-wrap: wrap;
      gap: 4px 10px;
      align-items: baseline;
      border: 0;
      background: none;
      text-align: left;
      cursor: pointer;
      padding: 10px 16px 10px 8px;
    }
    .item-title {
      overflow-wrap: anywhere;
    }
    li.done .item-title {
      text-decoration: line-through;
      color: var(--om-muted);
    }
    .meta {
      display: flex;
      gap: 8px;
      margin-left: auto;
      font-size: 13px;
      color: var(--om-muted);
    }
    .qty-label {
      font-weight: 500;
      color: var(--primary-text-color);
    }
    .late {
      color: var(--error-color);
      font-weight: 500;
    }
    .prio {
      font-weight: 700;
    }
    .prio.p3 {
      color: var(--error-color);
    }
    .prio.p2 {
      color: var(--warning-color, #e0a557);
    }
    .who {
      background: var(--om-surface);
      border-radius: 99px;
      padding: 0 7px;
    }
    .done-head {
      display: flex;
      justify-content: space-between;
      padding: 8px 16px 0;
    }
    .backdrop {
      position: fixed;
      inset: 0;
      background: rgba(0, 0, 0, 0.45);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 16px;
      z-index: 9;
      overflow: auto;
    }
    .dialog {
      width: 100%;
      max-width: 440px;
      background: var(--card-background-color);
      border-radius: 12px;
      padding: 12px 16px 16px;
      display: flex;
      flex-direction: column;
      gap: 10px;
      box-shadow: 0 8px 30px rgba(0, 0, 0, 0.3);
    }
    .dialog-head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-weight: 500;
      font-size: 17px;
    }
    fieldset {
      border: 0;
      padding: 0;
      margin: 0;
      display: flex;
      flex-direction: column;
      gap: 10px;
      min-width: 0;
    }
    label {
      display: flex;
      flex-direction: column;
      gap: 4px;
      font-size: 12px;
      color: var(--om-muted);
    }
    .grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
    }
  `;
}

if (!customElements.get("ourmatters-card")) customElements.define("ourmatters-card", OurMattersCard);

declare global {
  interface Window {
    customCards?: {
      type: string;
      name: string;
      description: string;
      preview?: boolean;
      documentationURL?: string;
      getEntitySuggestion?: (hass: Hass, entityId: string) => { config: CardConfig } | null;
    }[];
  }
}

/** Karta od razu z listą dla encji todo OurMatters (wybór karty → „Według encji”). */
function suggestForEntity(hass: Hass, entityId: string): { config: CardConfig } | null {
  if (!entityId.startsWith("todo.")) return null;
  const { list_id, entry_id } = hass.states[entityId]?.attributes ?? {};
  // `entry_id` mają tylko encje tej integracji.
  if (typeof list_id !== "string" || typeof entry_id !== "string") return null;
  const severalSpaces = Object.entries(hass.states).some(
    ([id, s]) => id.startsWith("todo.") && s.attributes.list_id && s.attributes.entry_id && s.attributes.entry_id !== entry_id,
  );
  return { config: { type: "custom:ourmatters-card", ...(severalSpaces ? { entry_id } : {}), list: list_id } };
}

window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "ourmatters-card")) {
  window.customCards.push({
    type: "ourmatters-card",
    name: "OurMatters",
    description: "Listy zakupów i zadań OurMatters z edycją pozycji.",
    preview: true,
    documentationURL: "https://github.com/mstachyra/ourmatters-home-assistant",
    getEntitySuggestion: suggestForEntity,
  });
}

console.info(`%c ourmatters-card %c ${VERSION} `, "background:#2f6f4f;color:#fff;border-radius:3px 0 0 3px", "background:#ddd;color:#333;border-radius:0 3px 3px 0");
