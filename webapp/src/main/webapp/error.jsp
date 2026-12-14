<%@ page contentType="text/html;charset=UTF-8" language="java" isErrorPage="true" %>
<%@ page import="medibook.Html, medibook.Config" %>
<%
    String ctx = request.getContextPath();
    Integer code = (Integer) request.getAttribute("jakarta.servlet.error.status_code");
    String custom = request.getAttribute("error_message") == null ? null : request.getAttribute("error_message").toString();
    String message = custom != null ? custom
            : (code != null && code == 404) ? "Page not found."
            : "Something went wrong. Please try again.";
    if (code != null && code >= 500) response.setStatus(code);
%>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title><%= Html.esc(Config.CLINIC_NAME) %> · Error</title>
  <link rel="stylesheet" href="<%= ctx %>/css/style.css">
</head>
<body>
<div class="wrap"><div class="card">
  <h1>Oops<%= code != null ? " (" + code + ")" : "" %></h1>
  <p class="sub">We hit a problem.</p>
  <div class="alert err"><%= Html.esc(message) %></div>
  <a href="<%= ctx %>/index.jsp">&larr; Back to home</a>
</div></div>
</body>
</html>
