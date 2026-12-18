export interface StoreInfo {
  store_id: string;
  merchant_name: string;
  store_name: string;
  location: string;
  phone: string;
  gstin: string;
  currency: string;
  low_stock_days: number;
  critical_stock_days: number;
  overstock_days: number;
  expiry_alert_days: number;
  is_demo_default: boolean;
}

export interface ProductItem {
  product_id: string;
  store_id: string;
  product_name: string;
  category: string;
  purchase_price: number;
  selling_price: number;
  available_units: number;
  supplier: string;
  distributor_id: string;
  expiry_date: string;
  last_updated: string;
  average_daily_sales: number;
  coverage_days: number | null;
  status: 'Healthy' | 'Low stock' | 'Critical' | 'Overstocked';
  inventory_value: number;
  retail_value: number;
}

export interface DashboardData {
  store: {
    store_id: string;
    merchant_name: string;
    store_name: string;
    location: string;
    currency: string;
  };
  date_filter: {
    range: string;
    start_date: string;
    end_date: string;
  };
  kpis: {
    total_products: number;
    inventory_value: number;
    retail_value: number;
    total_sales_revenue: number;
    total_units_sold: number;
    nearing_stockout_count: number;
    critical_stock_count: number;
    overstocked_count: number;
    upcoming_expiry_count: number;
  };
  daily_sales_trend: Array<{ date: string; revenue: number; units: number }>;
  monthly_sales_trend: Array<{ month: string; revenue: number; units: number }>;
  inventory_distribution: Array<{ category: string; sku_count: number; units: number; value: number }>;
  top_selling_products: Array<{
    product_id: string;
    product_name: string;
    category: string;
    units_sold: number;
    revenue: number;
  }>;
  expiry_alerts: Array<{
    product_id: string;
    product_name: string;
    category: string;
    available_units: number;
    expiry_date: string;
    days_remaining: number;
    at_risk_value: number;
  }>;
  recent_invoices: Array<{
    invoice_id: string;
    invoice_number: string;
    distributor_name: string;
    invoice_date: string;
    total_amount: number;
    status: string;
    source: string;
  }>;
  ai_insights: BusinessInsight[];
}

export interface BusinessInsight {
  id: string;
  type: string;
  severity: 'positive' | 'info' | 'warning' | 'critical';
  title: string;
  detail: string;
  metric: string;
}

export interface ExtractedInvoiceLine {
  product_name: string;
  quantity: number;
  unit_price: number;
  line_total: number;
  matched_product_id?: string | null;
  matched_product_name?: string | null;
  previous_purchase_price?: number | null;
  price_change_pct?: number | null;
}

export interface OCRResult {
  store_id: string;
  filename: string;
  saved_filename: string;
  preview_url: string;
  file_hash: string;
  ocr_engine: string;
  ocr_confidence: number;
  raw_text: string;
  extracted: {
    distributor_name: string;
    invoice_number: string;
    invoice_date: string;
    invoice_date_detected: boolean;
    subtotal: number;
    tax_amount: number;
    tax_detected: boolean;
    total_amount: number;
    items: ExtractedInvoiceLine[];
    price_alerts: string[];
  };
  consistency_checks: {
    is_duplicate: boolean;
    is_duplicate_hash: boolean;
    is_duplicate_number: boolean;
    arithmetic_mismatch: boolean;
    computed_subtotal: number;
    expected_total: number;
    errors: string[];
    warnings: string[];
    verification_disclaimer: string;
  };
}

export interface SampleInvoiceSpec {
  filename: string;
  title: string;
  description: string;
  format: string;
  distributor: string;
  invoice_number: string;
  expected_total: number;
  synthetic_notice: string;
}

export interface ForecastResponse {
  store_id: string;
  product_id: string;
  product_name: string;
  category: string;
  horizon_days: number;
  model_used: string;
  model_label: string;
  selected_best_model: string;
  is_fallback: boolean;
  history_days_count: number;
  summary: {
    total_predicted_units: number;
    avg_predicted_daily: number;
    recent_7d_avg: number;
    recent_30d_avg: number;
    trend_vs_30d_pct: number;
  };
  historical_series: Array<{ date: string; units_sold: number }>;
  forecast_series: Array<{
    date: string;
    predicted_units: number;
    lower_bound: number;
    upper_bound: number;
    baseline_ma: number;
    is_weekend: boolean;
    is_festival: boolean;
    festival_name: string;
  }>;
  actual_vs_predicted: Array<{
    date: string;
    actual: number;
    predicted: number;
    moving_average: number;
  }>;
  model_comparison: Record<
    string,
    {
      label: string;
      validation: { mae: number; rmse: number; wape: number };
      test: { mae: number; rmse: number; wape: number };
    }
  >;
  feature_importances: Record<string, number>;
  explanation: string;
  limitations: string[];
}

export interface StockoutItem {
  product_id: string;
  product_name: string;
  category: string;
  supplier: string;
  current_stock: number;
  predicted_daily_demand: number;
  predicted_demand: number;
  expected_shortage: number;
  coverage_days: number;
  estimated_stockout_date: string | null;
  status: 'Critical' | 'Low stock' | 'Healthy' | 'Overstocked';
  trend_7d_vs_30d_pct: number;
  explanation: string;
}
