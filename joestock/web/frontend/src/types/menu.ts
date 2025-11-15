export interface MenuItem {
  type: string;
  name: string;
  url: string;
  icon?: string;
  tableName?: string;
  spaPath?: string | null;
  columns?: string[];
  columnNames?: string[];
  orderColumns?: string | null;
  orderBy?: string | null;
  isRealtime?: boolean;
}

export interface MenuSection {
  type: string;
  icon?: string;
  items: MenuItem[];
}

