/** Item 数据模型 */

/**
 * 商品状态枚举值
 */
const ITEM_STATUSES = ["in_stock", "low_stock", "out_of_stock"];

/**
 * 根据库存量和补货阈值计算商品状态。
 *
 * 注意：内部字段使用 snake_case（reorder_threshold, created_at, updated_at），
 * 但对外 API 契约使用 camelCase（reorderThreshold, createdAt, updatedAt），
 * 路由层序列化时需做字段名映射。
 *
 * @param {number} quantity
 * @param {number} reorderThreshold
 * @returns {string} "in_stock" | "low_stock" | "out_of_stock"
 */
function computeStatus(quantity, reorderThreshold) {
  if (quantity <= 0) return "out_of_stock";
  if (quantity <= reorderThreshold) return "low_stock";
  return "in_stock";
}

/**
 * 创建 Item 对象
 * @param {object} params
 * @param {string} params.id
 * @param {string} params.name
 * @param {number} params.quantity
 * @param {number} params.reorderThreshold
 * @param {string} [params.status]
 * @param {string} [params.createdAt]
 * @param {string} [params.updatedAt]
 * @returns {object}
 */
function createItem({
  id,
  name,
  quantity,
  reorderThreshold,
  status,
  createdAt,
  updatedAt,
}) {
  const now = new Date().toISOString();
  return {
    id,
    name,
    quantity,
    reorderThreshold,
    status: status || computeStatus(quantity, reorderThreshold),
    createdAt: createdAt || now,
    updatedAt: updatedAt || now,
  };
}

module.exports = { createItem, computeStatus, ITEM_STATUSES };
