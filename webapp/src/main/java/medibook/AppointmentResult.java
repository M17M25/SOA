package medibook;

/** Reply of Appointment POST /api/appointments/book (201). */
public class AppointmentResult {
    private int appointmentId;
    private int patientId;
    private int doctorId;
    private int slotId;
    private String reason;
    private String status;
    private String notificationStatus; // SENT or FAILED

    public int getAppointmentId()          { return appointmentId; }
    public int getDoctorId()               { return doctorId; }
    public int getSlotId()                 { return slotId; }
    public String getReason()              { return reason; }
    public String getStatus()              { return status; }
    public String getNotificationStatus()  { return notificationStatus; }
}
