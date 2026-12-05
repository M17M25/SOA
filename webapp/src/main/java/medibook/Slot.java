package medibook;

/** One time slot from the Doctor & Schedule service. */
public class Slot {
    private int slotId;
    private int doctorId;
    private String slotDate;
    private String startTime;
    private String status;

    public int getSlotId() { return slotId; }
    public int getDoctorId() { return doctorId; }
    public String getStatus() { return status; }

    /** Always YYYY-MM-DD, whatever the service sent. */
    public String getDateDisplay() { return Fmt.date(slotDate); }
    /** Always HH:MM, whatever the service sent. */
    public String getTimeDisplay() { return Fmt.time(startTime); }
}
