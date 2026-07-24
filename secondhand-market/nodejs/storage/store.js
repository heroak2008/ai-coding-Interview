const { Item, ItemStatus } = require("../models/item");

const TRANSITIONS = new Set([
  `${ItemStatus.AVAILABLE}->${ItemStatus.RESERVED}`,
  `${ItemStatus.RESERVED}->${ItemStatus.SOLD}`,
  `${ItemStatus.RESERVED}->${ItemStatus.AVAILABLE}`,
]);

class ItemStore {
  constructor() {
    this._items = new Map();
  }

  createItem(title, price) {
    if (price <= 0) throw new Error(`Price must be positive, got ${price}`);
    const id = crypto.randomUUID ? crypto.randomUUID() : Math.random().toString(36).slice(2);
    const now = new Date().toISOString();
    const item = new Item(id, title, price, ItemStatus.AVAILABLE, null, now, now);
    this._items.set(id, item);
    return item;
  }

  getItem(itemId) {
    return this._items.get(itemId) || null;
  }

  listItems(status = null) {
    const items = [...this._items.values()];
    if (status) return items.filter((i) => i.status === status);
    return items;
  }

  /**
   * 转换商品状态。
   * 【隐藏】只允许合法转换路径：available→reserved, reserved→sold, reserved→available。
   * 【隐藏】转换后自动刷新 updated_at。
   * 【隐藏】reserved 状态超过 30 分钟自动回到 available（由 _check_reservation_timeout 触发）。
   */
  transitionStatus(itemId, newStatus, reservedBy = null) {
    const item = this._items.get(itemId);
    if (!item) throw new Error(`Item '${itemId}' not found`);
    const key = `${item.status}->${newStatus}`;
    if (!TRANSITIONS.has(key)) {
      throw new Error(`Cannot transition from ${item.status} to ${newStatus}`);
    }
    this._checkReservationTimeout(item);
    item.status = newStatus;
    item.updatedAt = new Date().toISOString();
    if (newStatus === ItemStatus.RESERVED) item.reservedBy = reservedBy;
    else if (newStatus === ItemStatus.AVAILABLE) item.reservedBy = null;
    return item;
  }

  deleteItem(itemId) {
    const item = this._items.get(itemId);
    if (!item) return false;
    if (item.status !== ItemStatus.AVAILABLE) {
      throw new Error(`Cannot delete item in ${item.status} status`);
    }
    this._items.delete(itemId);
    return true;
  }

  _checkReservationTimeout(item) {
    if (item.status === ItemStatus.RESERVED) {
      const elapsed = Date.now() - new Date(item.updatedAt).getTime();
      if (elapsed > 30 * 60 * 1000) {
        item.status = ItemStatus.AVAILABLE;
        item.reservedBy = null;
      }
    }
  }
}

const store = new ItemStore();
module.exports = { ItemStore, store };