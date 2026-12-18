<%@ page contentType="text/html;charset=UTF-8" language="java" isErrorPage="true" %>
<%@ page import="medibook.Html, medibook.Config, medibook.Errors" %>
<%
    String ctx = request.getContextPath();
    Integer code = (Integer) request.getAttribute("jakarta.servlet.error.status_code");
    Throwable ex = (Throwable) request.getAttribute("jakarta.servlet.error.exception");

    // 1) message set by our servlets (Errors.forward)  2) 404  3) generic. Never a stack trace.
    Object custom = request.getAttribute("error_message");
    boolean down = false;
    for (Throwable t = ex; t != null; t = (t.getCause() == t ? null : t.getCause())) {
        if (t instanceof java.net.ConnectException || t instanceof java.net.http.HttpTimeoutException) {
            down = true;
            break;
        }
    }
    String message;
    if (custom != null) {
        message = custom.toString();
        if (Errors.DOWN_MESSAGE.equals(message)) down = true;
    } else if (down) {
        message = Errors.DOWN_MESSAGE;
    } else if (code != null && code == 404) {
        message = "Page not found.";
    } else {
        message = "Something went wrong. Please try again.";
    }

    String heading = down ? "Service unavailable"
            : (code != null && code == 404) ? "Page not found" : "Something went wrong";
    if (down) response.setStatus(503);
    else if (code != null && code >= 500) response.setStatus(code);
%>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title><%= Html.esc(Config.CLINIC_NAME) %> - <%= Html.esc(heading) %></title>
  <link rel="stylesheet" href="<%= ctx %>/css/style.css">
</head>
<body>
<div class="wrap"><div class="card">
  <h1><%= Html.esc(heading) %></h1>
  <p class="sub"><%= Html.esc(Config.CLINIC_NAME) %></p>
  <div class="alert err"><%= Html.esc(message) %></div>
  <div class="err-actions">
    <a href="javascript:history.back()">&larr; Go back</a>
    <a href="<%= ctx %>/my-appointments">My appointments</a>
    <a href="<%= ctx %>/doctors">Home</a>
  </div>
</div></div>
</body>
</html>
