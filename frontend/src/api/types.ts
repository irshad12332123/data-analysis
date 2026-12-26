export interface FiltersResponse {
  categories: string[]
  min_date: string | null
  max_date: string | null
}

export interface Kpis {
  revenue: number
  orders: number
  units: number
  average_order_value: number
}

export interface MonthlyRevenue {
  month: string
  revenue: number
}

export interface CategoryRevenue {
  category: string
  revenue: number
}

export interface ProductRevenue {
  product_name: string
  revenue: number
}

export interface RecentSale {
  receipt_id: string
  sale_date: string
  product_name: string
  category: string
  quantity: number
  unit_price: number
  revenue: number
}

export interface DashboardResponse {
  kpis: Kpis
  monthly_revenue: MonthlyRevenue[]
  category_revenue: CategoryRevenue[]
  top_products: ProductRevenue[]
  recent_sales: RecentSale[]
  insights?: { items: string[]; monthly_growth_pct: number | null }
}

export interface Dataset {
  id: string
  name: string
  filename: string | null
  is_synthetic: boolean
  total_rows: number
  valid_rows: number
  duplicates_removed: number
  invalid_rows: number
  created_at: string
}

export interface UploadIssue { row: number; receipt_id: string; reason: string }
export interface UploadSummary {
  dataset_id: string
  filename: string
  total_rows: number
  valid_rows: number
  duplicates_removed: number
  invalid_rows: number
  issues: UploadIssue[]
  status: 'completed'
}

export type UserRole = 'viewer' | 'analyst' | 'admin'
export interface UserProfile {
  id: string
  email: string
  full_name: string | null
  role: UserRole
  created_at: string
  updated_at: string
}

