package expansetracker.model;

public class Summary {
    private final double total;
    private final int count;
    private final DateRange dateRange;
    private final double avgAmount;

    public Summary(double total, int count, DateRange dateRange, double avgAmount) {
        this.total = total;
        this.count = count;
        this.dateRange = dateRange;
        this.avgAmount = avgAmount;
    }

    public double getTotal() { return total; }
    public int getCount() { return count; }
    public DateRange getDateRange() { return dateRange; }
    public double getAvgAmount() { return avgAmount; }
}