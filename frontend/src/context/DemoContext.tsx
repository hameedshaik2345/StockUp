import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api } from '../services/api';
import { StoreInfo } from '../types';

export interface ToastMessage {
  id: string;
  type: 'success' | 'error' | 'info' | 'warning';
  message: string;
}

interface DemoContextType {
  storeId: string;
  setStoreId: (id: string) => void;
  stores: StoreInfo[];
  currentStore: StoreInfo | null;
  refreshStores: () => Promise<void>;
  toasts: ToastMessage[];
  addToast: (type: ToastMessage['type'], message: string) => void;
  dismissToast: (id: string) => void;
}

const DemoContext = createContext<DemoContextType | undefined>(undefined);

export const DemoProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [storeId, setStoreIdState] = useState<string>(
    () => localStorage.getItem('stockup_store_id') || 'STR-001'
  );
  const [stores, setStores] = useState<StoreInfo[]>([]);
  const [toasts, setToasts] = useState<ToastMessage[]>([]);

  const setStoreId = useCallback((id: string) => {
    setStoreIdState(id);
    localStorage.setItem('stockup_store_id', id);
  }, []);

  const refreshStores = useCallback(async () => {
    try {
      const res = await api.get<StoreInfo[]>('/stores');
      setStores(res.data);
    } catch {
      // handled cleanly by individual views
    }
  }, []);

  useEffect(() => {
    refreshStores();
  }, [refreshStores]);

  const dismissToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const addToast = useCallback(
    (type: ToastMessage['type'], message: string) => {
      const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
      setToasts((prev) => [...prev, { id, type, message }]);
      setTimeout(() => dismissToast(id), 4500);
    },
    [dismissToast]
  );

  const currentStore = stores.find((s) => s.store_id === storeId) || stores[0] || null;

  return (
    <DemoContext.Provider
      value={{
        storeId,
        setStoreId,
        stores,
        currentStore,
        refreshStores,
        toasts,
        addToast,
        dismissToast,
      }}
    >
      {children}
    </DemoContext.Provider>
  );
};

export function useDemo(): DemoContextType {
  const ctx = useContext(DemoContext);
  if (!ctx) {
    throw new Error('useDemo must be used inside DemoProvider');
  }
  return ctx;
}
