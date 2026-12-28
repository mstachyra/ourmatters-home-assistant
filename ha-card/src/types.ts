export interface HassUser {
  id: string;
  name: string;
  is_admin: boolean;
}

export interface Hass {
  user?: HassUser;
  language: string;
  states: Record<string, { state: string; attributes: Record<string, unknown> }>;
  callWS<T>(msg: Record<string, unknown>): Promise<T>;
  connection: {
    subscribeMessage<T>(cb: (msg: T) => void, msg: Record<string, unknown>): Promise<() => Promise<void>>;
  };
}

export interface CardConfig {
  type: string;
  title?: string;
  entry_id?: string;
  /** Lista otwierana od razu: id, nazwa albo encja todo.* */
  list?: string;
  /** Pokazywane typy list na widoku przeglądu. */
  types?: ListType[];
  show_done?: boolean;
}

export type ListType = "todo" | "shopping";

export interface TaskList {
  id: string;
  name: string;
  type: ListType;
  icon: string | null;
  /** Dotyczy tylko list zakupów; starszy serwer nie zwraca pola. Do sprawdzania służy usesCategories(). */
  show_categories?: boolean;
  position: number;
  open_count: number;
  entity_id?: string | null;
}

export interface Item {
  id: string;
  list_id: string;
  title: string;
  notes: string | null;
  status: "open" | "done";
  position: number;
  due_at: string | null;
  priority: number | null;
  assignee_id: string | null;
  quantity: number | null;
  unit: string | null;
  category_id: string | null;
  store_id: string | null;
  completed_at: string | null;
  /** Stały produkt o tej nazwie; starszy serwer nie zwraca pola. */
  product_id?: string | null;
  version: number;
  created_at: string;
}

/** Stały produkt z Magazynu listy zakupów. */
export interface Product {
  id: string;
  list_id: string;
  name: string;
  category_id: string | null;
  stock: number;
  version: number;
}

export interface Catalog {
  id: string;
  name: string;
  sort_order: number;
}

export interface Category extends Catalog {
  /** Jedno emoji; starszy serwer nie zwraca pola. */
  icon?: string;
}

export interface Member {
  user_id: string;
  display_name: string;
  email: string;
  role: string;
}

/** Wpis integracji, czyli jedna przestrzeń. */
export interface EntryInfo {
  entry_id: string;
  title: string;
  space_id: string;
  space_name: string;
  can_write: boolean;
}

export interface ListsResult {
  entry_id: string;
  space_name: string;
  can_write: boolean;
  lists: TaskList[];
}

export interface ItemsResult {
  list: TaskList;
  items: Item[];
  categories: Category[];
  stores: Catalog[];
  members: Member[];
  can_write: boolean;
}

export interface ProductsResult {
  products: Product[];
}

export interface BuyResult {
  item: Item;
  /** `false`: pozycja jest na wagę albo objętość, więc jej ilość została. */
  changed: boolean;
}

export interface LiveEvent {
  entity: string;
  op: string;
  id: string;
  version: number;
  data: Record<string, unknown> | null;
  actor: string;
}
