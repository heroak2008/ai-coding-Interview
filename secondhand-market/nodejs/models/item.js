const ItemStatus = { AVAILABLE: "available", RESERVED: "reserved", SOLD: "sold" };

class Item {
  constructor(id, title, price, status = ItemStatus.AVAILABLE, reservedBy = null, createdAt, updatedAt) {
    this.id = id;
    this.title = title;
    this.price = price;
    this.status = status;
    this.reservedBy = reservedBy;
    this.createdAt = createdAt;
    this.updatedAt = updatedAt;
  }
}

module.exports = { Item, ItemStatus };