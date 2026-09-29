package expensetracker.model;

public class Expense {
    private final String id;
    private final String date;
    private final double amount;
    private final String category;
    private final String description;
    private final String paymentMethod;

    public Expense(String id, String date, double amount, String category, String description, String paymentMethod) {
        this.id = id;
        this.date = date;
        this.amount = amount;
        this.category = category;
        this.description = description;
        this.paymentMethod = paymentMethod;
    }

    public String getId() { return id; }
    public String getDate() { return date; }
    public double getAmount() { return amount; }
    public String getCategory() { return category; }
    public String getDescription() { return description; }
    public String getPaymentMethod() { return paymentMethod; }
}