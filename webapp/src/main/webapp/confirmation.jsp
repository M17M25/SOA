<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="medibook.Html, medibook.Confirmation, medibook.BookServlet, medibook.Config" %>
<%
    String ctx = request.getContextPath();
    Confirmation c = (Confirmation) session.getAttribute(BookServlet.SESSION_CONFIRMATION);
    // Nothing to show (opened directly / session expired)? Back to the doctor list.
    if (c == null) {
        response.sendRedirect(ctx + "/doctors");
        return;
    }
%>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Booking confirmed - <%= Html.esc(Config.CLINIC_NAME) %></title>
  <link rel="stylesheet" href="<%= ctx %>/css/style.css">
</head>
<body>
<div class="wrap wide"><div class="card">
  <h1>Booking confirmed</h1>
  <p class="sub">Your appointment number is <strong>#<%= c.getAppointmentId() %></strong></p>

  <div class="alert <%= c.isNotificationSent() ? "ok" : "info" %>">
    Notification: <%= Html.esc(c.getNotificationDisplay()) %>
  </div>

  <table class="bill">
    <tr><td>Appointment #</td><td><%= c.getAppointmentId() %></td></tr>
    <tr><td>Doctor</td><td><%= Html.esc(c.getDoctorName()) %></td></tr>
    <tr><td>Room</td><td><%= Html.esc(c.getRoom()) %></td></tr>
    <tr><td>Date</td><td><%= Html.esc(c.getDate()) %></td></tr>
    <tr><td>Time</td><td><%= Html.esc(c.getTime()) %></td></tr>
    <tr><td>Reason</td><td><%= Html.esc(c.getReason()) %></td></tr>
    <tr class="total"><td>Total</td><td><%= Html.esc(c.getTotalDisplay()) %></td></tr>
  </table>

  <a href="<%= ctx %>/doctors">&larr; Book another appointment</a>
  &nbsp;&middot;&nbsp; <a href="<%= ctx %>/my-appointments">My appointments</a>
  &nbsp;&middot;&nbsp; <a href="<%= ctx %>/logout">Log out</a>
</div></div>
</body>
</html>
