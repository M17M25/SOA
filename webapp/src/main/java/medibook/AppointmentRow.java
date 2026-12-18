package medibook;

/** One row of my-appointments.jsp (appointment + doctor + slot details, ready to print). */
public class AppointmentRow {
    private final int appointmentId;
    private final String doctorName;
    private final String room;
    private final String date;
    private final String time;
    private final String reason;
    private final String status;

    public AppointmentRow(int appointmentId, String doctorName, String room,
                          String date, String time, String reason, String status) {
        this.appointmentId = appointmentId;
        this.doctorName = doctorName;
        this.room = room;
        this.date = date;
        this.time = time;
        this.reason = reason;
        this.status = status == null ? "" : status;
    }

    public int getAppointmentId() { return appointmentId; }
    public String getDoctorName() { return doctorName; }
    public String getRoom()       { return room; }
    public String getDate()       { return date; }
    public String getTime()       { return time; }
    public String getReason()     { return (reason == null || reason.isBlank()) ? "-" : reason; }
    public String getStatus()     { return status; }

    /** Cancel and Reschedule buttons only appear on CONFIRMED rows. */
    public boolean isActionable() { return "CONFIRMED".equals(status); }

    /** CSS class suffix for the status badge. */
    public String getStatusClass() { return status.toLowerCase(); }
}
