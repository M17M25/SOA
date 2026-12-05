package com.medibook.model;

import com.medibook.util.Fmt;

public class Doctor {
    private int doctorId;
    private String name;
    private String specialty;
    private double consultationFee; // Gson also accepts "600.00" (string) here
    private String room;

    public int getDoctorId() { return doctorId; }
    public String getName() { return name; }
    public String getSpecialty() { return specialty; }
    public double getConsultationFee() { return consultationFee; }
    public String getRoom() { return room; }
    public String getFeeDisplay() { return Fmt.money(consultationFee); }
}
