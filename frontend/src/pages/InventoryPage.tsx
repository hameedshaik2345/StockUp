import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Search,
  Plus,
  Download,
  Edit2,
  Trash2,
  History,
  ShoppingCart,
  ArrowUpDown,
  X,
  Package,
} from 'lucide-react';
import { api, API_BASE_URL, formatINR } from '../services/api';
import { useDemo } from '../context/DemoContext';
import { ProductItem } from '../types';
import { EmptyState, ErrorBanner, SkeletonCard, StatusBadge } from '../components/UI';

const CATEGORIES = [
  'All',
  'Rice',
  'Cooking oil',
  'Sugar',
  'Pulses',
  'Biscuits',
  'Dairy products',
  'Snacks',
  'Beverages',
  'Personal care',
  'Household products',
];

export const InventoryPage: React.FC = () => {
  const { storeId, addToast } = useDemo();

  const [products, setProducts] = useState<ProductItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('All');
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('asc');
  const [sortBy, setSortBy] = useState<'product_name' | 'available_units'>('available_units');

  // Modals
  const [showAddEdit, setShowAddEdit] = useState(false);
  const [editingProd, setEditingProd] = useState<ProductItem | null>(null);
  const [formState, setFormState] = useState({
    product_name: '',
    category: 'Rice',
    purchase_price: 100,
    selling_price: 120,
    available_units: 25,
    supplier: 'Deccan Agro Distributors Pvt Ltd',
    expiry_date: '2027-06-30',
    average_daily_sales: 2.5,
  });

  const [deleteTarget, setDeleteTarget] = useState<ProductItem | null>(null);
  const [saleTarget, setSaleTarget] = useState<ProductItem | null>(null);
  const [saleUnits, setSaleUnits] = useState(1);

  const [historyTarget, setHistoryTarget] = useState<ProductItem | null>(null);
  const [historyData, setHistoryData] = useState<{
    movements: any[];
    purchases: any[];
    price_history: any[];
  } | null>(null);

  const loadProducts = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get<ProductItem[]>(`/products/${storeId}`, {
        params: {
          search,
          category: category === 'All' ? '' : category,
          sort_by: sortBy,
          sort_order: sortOrder,
        },
      });
      setProducts(res.data);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to load store inventory.');
    } finally {
      setLoading(false);
    }
  }, [storeId, search, category, sortBy, sortOrder]);

  useEffect(() => {
    loadProducts();
  }, [loadProducts]);

  const openAddModal = () => {
    setEditingProd(null);
    setFormState({
      product_name: '',
      category: 'Rice',
      purchase_price: 100,
      selling_price: 120,
      available_units: 25,
      supplier: 'Deccan Agro Distributors Pvt Ltd',
      expiry_date: '2027-06-30',
      average_daily_sales: 2.5,
    });
    setShowAddEdit(true);
  };

  const openEditModal = (p: ProductItem) => {
    setEditingProd(p);
    setFormState({
      product_name: p.product_name,
      category: p.category,
      purchase_price: p.purchase_price,
      selling_price: p.selling_price,
      available_units: p.available_units,
      supplier: p.supplier,
      expiry_date: p.expiry_date,
      average_daily_sales: p.average_daily_sales,
    });
    setShowAddEdit(true);
  };

  const handleSaveProduct = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      if (editingProd) {
        await api.put(`/products/${storeId}/${editingProd.product_id}`, formState);
        addToast('success', `Updated ${formState.product_name}`);
      } else {
        await api.post(`/products/${storeId}`, formState);
        addToast('success', `Added ${formState.product_name} to inventory`);
      }
      setShowAddEdit(false);
      loadProducts();
    } catch (err: any) {
      addToast('error', err?.response?.data?.detail || 'Could not save product.');
    }
  };

  const handleDeleteConfirm = async () => {
    if (!deleteTarget) return;
    try {
      await api.delete(`/products/${storeId}/${deleteTarget.product_id}`);
      addToast('success', `Deleted ${deleteTarget.product_name}`);
      setDeleteTarget(null);
      loadProducts();
    } catch (err: any) {
      addToast('error', err?.response?.data?.detail || 'Failed to delete product.');
    }
  };

  const handleRecordSale = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!saleTarget) return;
    try {
      const res = await api.post(`/sales/${storeId}`, {
        product_id: saleTarget.product_id,
        units_sold: saleUnits,
      });
      addToast(
        'success',
        `Recorded sale of ${saleUnits} units (${formatINR(res.data.revenue_recorded)})`
      );
      setSaleTarget(null);
      loadProducts();
    } catch (err: any) {
      addToast('error', err?.response?.data?.detail || 'Could not record sale.');
    }
  };

  const openHistory = async (p: ProductItem) => {
    setHistoryTarget(p);
    setHistoryData(null);
    try {
      const res = await api.get(`/products/${storeId}/${p.product_id}/history`);
      setHistoryData(res.data);
    } catch {
      addToast('error', 'Failed to load product movement history.');
    }
  };

  const summary = useMemo(() => {
    const val = products.reduce((a, p) => a + p.inventory_value, 0);
    const units = products.reduce((a, p) => a + p.available_units, 0);
    return { count: products.length, val, units };
  }, [products]);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-[#102A43]">Inventory Management</h1>
          <p className="text-xs text-slate-500 mt-0.5">
            {summary.count} SKUs • {summary.units.toLocaleString('en-IN')} total units • Stock
            value {formatINR(summary.val)}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <a
            href={`${API_BASE_URL}/products/${storeId}/export/csv`}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-white border border-slate-200 text-xs font-semibold text-slate-700 hover:bg-slate-50 transition"
          >
            <Download className="w-4 h-4" /> Export CSV
          </a>
          <button
            onClick={openAddModal}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#176BCA] hover:bg-[#1359A8] text-white text-xs font-semibold transition"
          >
            <Plus className="w-4 h-4" /> Add Product
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="bg-white rounded-xl border border-slate-200/80 p-4 shadow-sm flex flex-col md:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by product name, ID, or supplier..."
            className="w-full pl-9 pr-3 py-2 text-xs border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#176BCA]"
          />
        </div>
        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="text-xs border border-slate-200 rounded-lg px-3 py-2 bg-white text-[#102A43]"
        >
          {CATEGORIES.map((c) => (
            <option key={c} value={c}>
              Category: {c}
            </option>
          ))}
        </select>
        <button
          onClick={() => {
            setSortBy('available_units');
            setSortOrder((o) => (o === 'asc' ? 'desc' : 'asc'));
          }}
          className="inline-flex items-center gap-1.5 px-3 py-2 text-xs font-medium border border-slate-200 rounded-lg bg-slate-50 hover:bg-slate-100 text-[#102A43]"
        >
          <ArrowUpDown className="w-3.5 h-3.5" />
          Stock: {sortOrder === 'asc' ? 'Low to High' : 'High to Low'}
        </button>
      </div>

      {error && <ErrorBanner message={error} onRetry={loadProducts} />}

      {loading ? (
        <SkeletonCard className="h-72" />
      ) : products.length === 0 ? (
        <EmptyState
          icon={<Package className="w-6 h-6" />}
          title="No matching products found"
          description="Try clearing your search filter or add a new SKU to the store."
          action={
            <button
              onClick={openAddModal}
              className="px-4 py-2 rounded-lg bg-[#176BCA] text-white text-xs font-semibold"
            >
              Add Product
            </button>
          }
        />
      ) : (
        <div className="bg-white rounded-xl border border-slate-200/80 shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
                <tr>
                  <th className="p-3 font-semibold">ID</th>
                  <th className="p-3 font-semibold">Product Name</th>
                  <th className="p-3 font-semibold">Category</th>
                  <th className="p-3 font-semibold text-right">Buy / Sell</th>
                  <th className="p-3 font-semibold text-right">Available</th>
                  <th className="p-3 font-semibold text-right">Avg Daily</th>
                  <th className="p-3 font-semibold">Supplier</th>
                  <th className="p-3 font-semibold">Expiry</th>
                  <th className="p-3 font-semibold">Status</th>
                  <th className="p-3 font-semibold text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {products.map((p) => (
                  <tr key={p.product_id} className="hover:bg-slate-50/80">
                    <td className="p-3 font-mono text-[11px] text-slate-500">{p.product_id}</td>
                    <td className="p-3 font-semibold text-[#102A43]">{p.product_name}</td>
                    <td className="p-3 text-slate-600">{p.category}</td>
                    <td className="p-3 text-right">
                      <span className="text-slate-500">{formatINR(p.purchase_price)}</span> /{' '}
                      <span className="font-semibold text-[#102A43]">
                        {formatINR(p.selling_price)}
                      </span>
                    </td>
                    <td className="p-3 text-right font-bold text-[#102A43]">
                      {p.available_units}
                    </td>
                    <td className="p-3 text-right text-slate-600">{p.average_daily_sales}/d</td>
                    <td className="p-3 text-slate-600 max-w-[150px] truncate">{p.supplier}</td>
                    <td className="p-3 text-slate-500">{p.expiry_date || '-'}</td>
                    <td className="p-3">
                      <StatusBadge status={p.status} />
                    </td>
                    <td className="p-3">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          onClick={() => {
                            setSaleTarget(p);
                            setSaleUnits(1);
                          }}
                          title="Record Sale"
                          className="p-1.5 rounded-lg border border-slate-200 text-[#008F83] hover:bg-teal-50"
                        >
                          <ShoppingCart className="w-3.5 h-3.5" />
                        </button>
                        <button
                          onClick={() => openHistory(p)}
                          title="Purchase & Movement History"
                          className="p-1.5 rounded-lg border border-slate-200 text-[#176BCA] hover:bg-blue-50"
                        >
                          <History className="w-3.5 h-3.5" />
                        </button>
                        <button
                          onClick={() => openEditModal(p)}
                          title="Edit Product"
                          className="p-1.5 rounded-lg border border-slate-200 text-slate-600 hover:bg-slate-100"
                        >
                          <Edit2 className="w-3.5 h-3.5" />
                        </button>
                        <button
                          onClick={() => setDeleteTarget(p)}
                          title="Delete Product"
                          className="p-1.5 rounded-lg border border-slate-200 text-red-600 hover:bg-red-50"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Add / Edit Modal */}
      {showAddEdit && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <form
            onSubmit={handleSaveProduct}
            className="bg-white rounded-2xl border border-slate-200 shadow-xl max-w-lg w-full p-6 space-y-4"
          >
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-[#102A43]">
                {editingProd ? 'Edit Product' : 'Add New Product'}
              </h3>
              <button type="button" onClick={() => setShowAddEdit(false)}>
                <X className="w-5 h-5 text-slate-400" />
              </button>
            </div>
            <div className="grid sm:grid-cols-2 gap-3 text-xs">
              <div className="sm:col-span-2">
                <label className="block font-semibold text-slate-600 mb-1">Product Name</label>
                <input
                  required
                  type="text"
                  value={formState.product_name}
                  onChange={(e) => setFormState({ ...formState, product_name: e.target.value })}
                  className="w-full border border-slate-300 rounded-lg px-3 py-2"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-600 mb-1">Category</label>
                <select
                  value={formState.category}
                  onChange={(e) => setFormState({ ...formState, category: e.target.value })}
                  className="w-full border border-slate-300 rounded-lg px-3 py-2"
                >
                  {CATEGORIES.filter((c) => c !== 'All').map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block font-semibold text-slate-600 mb-1">Supplier</label>
                <input
                  required
                  type="text"
                  value={formState.supplier}
                  onChange={(e) => setFormState({ ...formState, supplier: e.target.value })}
                  className="w-full border border-slate-300 rounded-lg px-3 py-2"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-600 mb-1">
                  Purchase Price (INR)
                </label>
                <input
                  required
                  type="number"
                  step="0.01"
                  value={formState.purchase_price}
                  onChange={(e) =>
                    setFormState({ ...formState, purchase_price: Number(e.target.value) })
                  }
                  className="w-full border border-slate-300 rounded-lg px-3 py-2"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-600 mb-1">
                  Selling Price (INR)
                </label>
                <input
                  required
                  type="number"
                  step="0.01"
                  value={formState.selling_price}
                  onChange={(e) =>
                    setFormState({ ...formState, selling_price: Number(e.target.value) })
                  }
                  className="w-full border border-slate-300 rounded-lg px-3 py-2"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-600 mb-1">Available Units</label>
                <input
                  required
                  type="number"
                  min={0}
                  value={formState.available_units}
                  onChange={(e) =>
                    setFormState({ ...formState, available_units: Number(e.target.value) })
                  }
                  className="w-full border border-slate-300 rounded-lg px-3 py-2"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-600 mb-1">Expiry Date</label>
                <input
                  type="date"
                  value={formState.expiry_date}
                  onChange={(e) => setFormState({ ...formState, expiry_date: e.target.value })}
                  className="w-full border border-slate-300 rounded-lg px-3 py-2"
                />
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setShowAddEdit(false)}
                className="px-4 py-2 rounded-lg border border-slate-200 text-xs font-semibold"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="px-5 py-2 rounded-lg bg-[#176BCA] text-white text-xs font-semibold"
              >
                {editingProd ? 'Save Changes' : 'Create Product'}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Record Sale Modal */}
      {saleTarget && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <form
            onSubmit={handleRecordSale}
            className="bg-white rounded-2xl border border-slate-200 shadow-xl max-w-sm w-full p-6 space-y-4"
          >
            <h3 className="text-base font-bold text-[#102A43]">Record Product Sale</h3>
            <p className="text-xs text-slate-600">
              {saleTarget.product_name} • Available: <strong>{saleTarget.available_units}</strong>{' '}
              units at {formatINR(saleTarget.selling_price)} each
            </p>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Units Sold</label>
              <input
                type="number"
                min={1}
                max={Math.max(1, saleTarget.available_units)}
                value={saleUnits}
                onChange={(e) => setSaleUnits(Number(e.target.value))}
                className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm"
              />
            </div>
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setSaleTarget(null)}
                className="px-4 py-2 rounded-lg border border-slate-200 text-xs font-semibold"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="px-4 py-2 rounded-lg bg-[#008F83] text-white text-xs font-semibold"
              >
                Confirm Sale ({formatINR(saleUnits * saleTarget.selling_price)})
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Delete Confirmation Modal */}
      {deleteTarget && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl border border-slate-200 shadow-xl max-w-sm w-full p-6 space-y-4">
            <h3 className="text-base font-bold text-[#102A43]">Confirm Delete Product</h3>
            <p className="text-xs text-slate-600">
              Are you sure you want to remove <strong>{deleteTarget.product_name}</strong> (
              {deleteTarget.product_id}) from store inventory?
            </p>
            <div className="flex justify-end gap-2">
              <button
                onClick={() => setDeleteTarget(null)}
                className="px-4 py-2 rounded-lg border border-slate-200 text-xs font-semibold"
              >
                Cancel
              </button>
              <button
                onClick={handleDeleteConfirm}
                className="px-4 py-2 rounded-lg bg-red-600 text-white text-xs font-semibold"
              >
                Delete
              </button>
            </div>
          </div>
        </div>
      )}

      {/* History Modal */}
      {historyTarget && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl border border-slate-200 shadow-xl max-w-2xl w-full p-6 max-h-[85vh] flex flex-col">
            <div className="flex items-center justify-between pb-3 border-b border-slate-200">
              <div>
                <h3 className="text-base font-bold text-[#102A43]">
                  Inventory & Purchase History
                </h3>
                <p className="text-xs text-slate-500">
                  {historyTarget.product_name} ({historyTarget.product_id})
                </p>
              </div>
              <button onClick={() => setHistoryTarget(null)}>
                <X className="w-5 h-5 text-slate-400" />
              </button>
            </div>

            <div className="overflow-y-auto py-4 space-y-5 flex-1 text-xs">
              {!historyData ? (
                <div className="py-10 text-center text-slate-500">Loading history...</div>
              ) : (
                <>
                  <div>
                    <h4 className="font-bold text-[#102A43] mb-2">
                      Recent Distributor Purchases ({historyData.purchases.length})
                    </h4>
                    {historyData.purchases.length === 0 ? (
                      <p className="text-slate-500">No invoice purchase records yet.</p>
                    ) : (
                      <table className="w-full text-left border border-slate-200 rounded-lg">
                        <thead className="bg-slate-50">
                          <tr>
                            <th className="p-2">Date</th>
                            <th className="p-2">Invoice</th>
                            <th className="p-2">Supplier</th>
                            <th className="p-2 text-right">Qty</th>
                            <th className="p-2 text-right">Unit Cost</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                          {historyData.purchases.slice(0, 8).map((pur, idx) => (
                            <tr key={idx}>
                              <td className="p-2">{pur.invoice_date}</td>
                              <td className="p-2 font-medium">{pur.invoice_number}</td>
                              <td className="p-2">{pur.distributor_name}</td>
                              <td className="p-2 text-right">+{pur.quantity}</td>
                              <td className="p-2 text-right">{formatINR(pur.unit_price)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    )}
                  </div>

                  <div>
                    <h4 className="font-bold text-[#102A43] mb-2">
                      Inventory Movement Ledger ({historyData.movements.length})
                    </h4>
                    <table className="w-full text-left border border-slate-200 rounded-lg">
                      <thead className="bg-slate-50">
                        <tr>
                          <th className="p-2">Date</th>
                          <th className="p-2">Type</th>
                          <th className="p-2 text-right">Delta</th>
                          <th className="p-2">Reference</th>
                          <th className="p-2">Notes</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {historyData.movements.slice(0, 15).map((m) => (
                          <tr key={m.movement_id}>
                            <td className="p-2">{m.movement_date}</td>
                            <td className="p-2 font-semibold">{m.movement_type}</td>
                            <td
                              className={`p-2 text-right font-bold ${
                                m.quantity_delta >= 0 ? 'text-emerald-600' : 'text-red-600'
                              }`}
                            >
                              {m.quantity_delta >= 0 ? `+${m.quantity_delta}` : m.quantity_delta}
                            </td>
                            <td className="p-2 font-mono text-[11px]">{m.reference}</td>
                            <td className="p-2 text-slate-600">{m.notes}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
