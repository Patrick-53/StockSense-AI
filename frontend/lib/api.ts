import axios from 'axios';

export const api = axios.create({
  baseURL: 'http://localhost:8000/api',
  headers: {
    'Content-Type': 'application/json',
  },
});

export interface Product {
  id: number;
  sku: string;
  name: string;
  current_stock: number;
  unit_cost: number;
}

export interface PurchaseOrder {
  id: number;
  sku: string;
  product_name: string;
  supplier: string;
  recommended_qty: number;
  total_cost: number;
  email_subject: string;
  email_body: string;
  created_at: string;
}
