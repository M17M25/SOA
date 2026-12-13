package medibook;

import java.io.Serializable;

/** Everything confirmation.jsp shows. Kept in the session so a page refresh never re-books. */
public class Confirmation implements Serializable {
    private static final long serialVersionUID = 1L;

    private final int appointmentId;
    private final String doctorName;
    private final String room;
    private final String date;
    private final String time;
    private final Double total;          // null if the invoice could not be read
    private final String reason;
    private final String notificationStatus;

    public Confirmation(int appointmentId, String doctorName, String room, String date,
                        String time, Double total, String reason, String notificationStatus) {
        this.appointmentId = appointmentId;
        this.doctorName = doctorName;
        this.room = room;
        this.date = date;
        this.time = time;
        this.total = total;
        this.reason = reason;
        this.notificationStatus = notificationStatus;
    }

    public int getAppointmentId() { return appointmentId; }
    public String getDoctorName() { return doctorName; }
    public String getRoom()       { return room; }
    public String getDate()       { return date; }
    public String getTime()       { return time; }
    public String getReason()     { return (reason == null || reason.isBlank()) ? "-" : reason; }

    public String getTotalDisplay() {
        return total == null ? "See invoice" : Fmt.money(total);
    }

    public boolean isNotificationSent() { return "SENT".equalsIgnoreCase(notificationStatus); }

    public String getNotificationDisplay() {
        return isNotificationSent()
                ? "Sent (email and SMS)"
                : "Failed - your booking is still confirmed";
    }
}
