<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%-- Opened directly without a doctor? Back to the doctor list. --%>
<c:if test="${empty requestScope.doctor}"><c:redirect url="/doctors"/></c:if>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Available slots - MediBook</title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 860px; margin: 2rem auto; padding: 0 1rem; color: #1a2233; }
    .meta { color: #556; margin-top: 0; }
    h2 { margin: 1.5rem 0 .5rem; border-bottom: 1px solid #dde3ee; padding-bottom: .25rem; }
    .slots { display: flex; flex-wrap: wrap; gap: .5rem; }
    a.slot { background: #e8f0ff; color: #1f4fd8; padding: .5rem .9rem; border-radius: 6px; text-decoration: none; font-weight: 600; }
    a.slot:hover { background: #1f4fd8; color: #fff; }
    form { margin: 1rem 0; display: flex; gap: .5rem; align-items: center; flex-wrap: wrap; }
    input, button { padding: .4rem .6rem; font-size: 1rem; }
    .empty { color: #667; }
  </style>
</head>
<body>
  <p><a href="${pageContext.request.contextPath}/doctors">&larr; All doctors</a></p>
  <h1><c:out value="${doctor.name}"/></h1>
  <p class="meta">
    <c:out value="${doctor.specialty}"/> &middot; Room <c:out value="${doctor.room}"/>
    &middot; Consultation fee <c:out value="${doctor.feeDisplay}"/>
  </p>

  <form method="get" action="${pageContext.request.contextPath}/slots">
    <input type="hidden" name="doctor_id" value="${doctor.doctorId}">
    <label for="date">Date:</label>
    <input type="date" id="date" name="date" value="${selectedDate}">
    <button type="submit">Filter</button>
    <c:if test="${not empty selectedDate}">
      <a href="${pageContext.request.contextPath}/slots?doctor_id=${doctor.doctorId}">Show all dates</a>
    </c:if>
  </form>

  <c:choose>
    <c:when test="${empty slotsByDate}">
      <p class="empty">No free slots right now.</p>
    </c:when>
    <c:otherwise>
      <c:forEach var="entry" items="${slotsByDate}">
        <h2><c:out value="${entry.key}"/></h2>
        <div class="slots">
          <c:forEach var="s" items="${entry.value}">
            <%-- book.jsp / QuoteServlet are built in Phase 2 --%>
            <a class="slot" href="${pageContext.request.contextPath}/quote?doctor_id=${doctor.doctorId}&slot_id=${s.slotId}">
              <c:out value="${s.timeDisplay}"/>
            </a>
          </c:forEach>
        </div>
      </c:forEach>
    </c:otherwise>
  </c:choose>
</body>
</html>
