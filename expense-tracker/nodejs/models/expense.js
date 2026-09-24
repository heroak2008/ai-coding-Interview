export class Expense {
  constructor({ id, date, amount, category, description, paymentMethod }) {
    this.id = id;
    this.date = date;
    this.amount = amount;
    this.category = category;
    this.description = description;
    this.paymentMethod = paymentMethod;
  }

  toJSON() {
    return {
      id: this.id,
      date: this.date,
      amount: this.amount,
      category: this.category,
      description: this.description,
      paymentMethod: this.paymentMethod,
    };
  }
}