package medibook;

/** Price breakdown from Billing POST /api/billing/quote (Gson fills the fields). */
public class Quote {
    private int patientId;
    private int doctorId;
    private double consultationFee;
    private double loyaltyDiscount;
    private String insurancePlan;   // null when the patient has no plan
    private double insuranceCovered;
    private double bookingFee;
    private double total;

    public double getConsultationFee()  { return consultationFee; }
    public double getLoyaltyDiscount()  { return loyaltyDiscount; }
    public String getInsurancePlan()    { return insurancePlan; }
    public double getInsuranceCovered() { return insuranceCovered; }
    public double getBookingFee()       { return bookingFee; }
    public double getTotal()            { return total; }
}
