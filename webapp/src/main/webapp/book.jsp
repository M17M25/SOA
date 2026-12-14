<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="medibook.Html, medibook.Fmt, medibook.Doctor, medibook.Slot, medibook.Quote, medibook.Config" %>
<%
    String ctx = request.getContextPath();
    Doctor doctor = (Doctor) request.getAttribute("doctor");
    Slot slot = (Slot) request.getAttribute("slot");
    Quote quote = (Quote) request.getAttribute("quote");
    // Opened directly (not through /quote)? Send the patient back to the doctor list.
    if (doctor == null || slot == null || quote == null) {
        response.sendRedirect(ctx + "/doctors");
        return;
    }
%>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Book appointment - <%= Html.esc(Config.CLINIC_NAME) %></title>
  <link rel="stylesheet" href="<%= ctx %>/css/style.css">
</head>
<body>
<div class="wrap wide"><div class="card">
  <h1>Book appointment</h1>
  <p class="who">
    <strong><%= Html.esc(doctor.getName()) %></strong> &middot; <%= Html.esc(doctor.getSpecialty()) %><br>
    Room <%= Html.esc(doctor.getRoom()) %> &middot;
    <%= Html.esc(slot.getDateDisplay()) %> at <%= Html.esc(slot.getTimeDisplay()) %>
  </p>

  <table class="bill">
    <tr><td>Consultation fee</td><td><%= Html.esc(Fmt.money(quote.getConsultationFee())) %></td></tr>
    <% if (quote.getLoyaltyDiscount() > 0) { %>
    <tr class="minus"><td>Loyalty discount</td><td>- <%= Html.esc(Fmt.money(quote.getLoyaltyDiscount())) %></td></tr>
    <% } %>
    <% if (quote.getInsurancePlan() != null) { %>
    <tr class="minus"><td>Insurance covered (<%= Html.esc(quote.getInsurancePlan()) %>)</td>
        <td>- <%= Html.esc(Fmt.money(quote.getInsuranceCovered())) %></td></tr>
    <% } %>
    <tr><td>Booking fee</td><td><%= Html.esc(Fmt.money(quote.getBookingFee())) %></td></tr>
    <tr class="total"><td>Total to pay</td><td><%= Html.esc(Fmt.money(quote.getTotal())) %></td></tr>
  </table>

  <form method="post" action="<%= ctx %>/book">
    <input type="hidden" name="doctor_id" value="<%= doctor.getDoctorId() %>">
    <input type="hidden" name="slot_id" value="<%= slot.getSlotId() %>">

    <label for="reason">Reason for visit (optional)</label>
    <textarea id="reason" name="reason" rows="3" maxlength="255"
              placeholder="e.g. Follow-up, headache, check-up"></textarea>
    <div class="hint">Max 255 characters</div>

    <button type="submit">Confirm booking</button>
  </form>
  <a class="btn-link" href="<%= ctx %>/slots?doctor_id=<%= doctor.getDoctorId() %>">&larr; Pick another time</a>
</div></div>
</body>
</html>
