/**
 * 内存商品存储层
 *
 * 提供所有 CRUD 操作和库存预留/补货逻辑。已完整实现，无需修改。
 */

const crypto = require("crypto");
const { createItem, computeStatus } = require("../models/item");

class ItemStore {
  constructor() {
    /** @type {Map<string, object>} */
    this._items = new Map();
  }

  /**
   * 创建商品。id 自动生成，status 根据数量自动判定。
   * @param {string} name
   * @param {number} quantity
   * @param {number} reorderThreshold
   * @returns {object}
   */
  createItem(name, quantity, reorderThreshold) {
    const item = createItem({
      id: crypto.randomUUID(),
      name,
      quantity,
      reorderThreshold,
    });
    this._items.set(item.id, item);
    return item;
  }

  /**
   * 根据 ID 获取商品，不存在返回 null。
   * @param {string} itemId
   * @returns {object|null}
   */
  getItem(itemId) {
    return this._items.get(itemId) || null;
  }

  /**
   * 获取商品列表，可按状态过滤。
   * @param {string|null} [status=null]
   * @returns {object[]}
   */
  listItems(status = null) {
    const items = [...this._items.values()];
    if (status !== null && status !== undefined) {
      return items.filter((it) => it.status === status);
    }
    return items;
  }

  /**
   * 根据当前 quantity 和 reorderThreshold 自动更新状态。
   * @param {string} itemId
   * @returns {object|null}
   */
  updateStatus(itemId) {
    const item = this._items.get(itemId);
    if (!item) return null;
    item.status = computeStatus(item.quantity, item.reorderThreshold);
    item.updatedAt = new Date().toISOString();
    return item;
  }

  /**
   * 预留库存（直接扣减 quantity）。
   *
   * 返回 { item, error }：
   * - 成功：{ item, error: null }
   * - 商品不存在：{ item: null, error: "not found" }
   * - 库存不足：{ item: null, error: "insufficient stock" }
   * - 数量无效：{ item: null, error: "invalid quantity" }
   * @param {string} itemId
   * @param {number} quantity
   * @returns {{item: object|null, error: string|null}}
   */
  reserve(itemId, quantity) {
    if (!Number.isInteger(quantity) || quantity <= 0) {
      return { item: null, error: "invalid quantity" };
    }
    const item = this._items.get(itemId);
    if (!item) {
      return { item: null, error: "not found" };
    }
    if (item.quantity < quantity) {
      return { item: null, error: "insufficient stock" };
    }
    item.quantity -= quantity;
    this.updateStatus(itemId);
    return { item, error: null };
  }

  /**
   * 补货（增加 quantity）。
   *
   * 返回 { item, error }：
   * - 成功：{ item, error: null }
   * - 商品不存在：{ item: null, error: "not found" }
   * - 数量无效：{ item: null, error: "invalid quantity" }
   * @param {string} itemId
   * @param {number} quantity
   * @returns {{item: object|null, error: string|null}}
   */
  restock(itemId, quantity) {
    if (!Number.isInteger(quantity) || quantity <= 0) {
      return { item: null, error: "invalid quantity" };
    }
    const item = this._items.get(itemId);
    if (!item) {
      return { item: null, error: "not found" };
    }
    item.quantity += quantity;
    this.updateStatus(itemId);
    return { item, error: null };
  }

  /**
   * 删除商品。返回 true 表示删除成功，false 表示商品不存在。
   * @param {string} itemId
   * @returns {boolean}
   */
  deleteItem(itemId) {
    return this._items.delete(itemId);
  }
}

// 全局存储实例
const store = new ItemStore();

module.exports = { store };
