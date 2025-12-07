export interface MenuItem {
  id?: number | null;
  parentId?: number | null;
  type: string;
  name: string;
  url: string;
  icon?: string;
  tableName?: string;
  spaPath?: string | null;
  columns?: string[];
  columnNames?: string[];
  order?: number;
  orderBy?: string | null;
  isRealtime?: boolean;
  isEnabled?: boolean;
  children?: MenuItem[];
}

export interface MenuSection {
  type: string;
  icon?: string;
  items: MenuItem[];
}

