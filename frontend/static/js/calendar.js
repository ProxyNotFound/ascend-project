import { Calendar } from "@fullcalendar/core";
import idLocale from "@fullcalendar/core/locales/id";
import dayGridPlugin from "@fullcalendar/daygrid";
import interactionPlugin from "@fullcalendar/interaction";
import timeGridPlugin from "@fullcalendar/timegrid";

const element = document.querySelector("#schedule-calendar");

if (element) {
  const details = document.querySelector("#calendar-event-details");
  const calendar = new Calendar(element, {
    plugins: [dayGridPlugin, timeGridPlugin, interactionPlugin],
    locale: idLocale,
    initialView: "dayGridMonth",
    height: "auto",
    headerToolbar: {
      left: "prev,next today",
      center: "title",
      right: "dayGridMonth,timeGridWeek,timeGridDay",
    },
    events: element.dataset.eventsUrl,
    dateClick(info) {
      const selectedDate = info.dateStr.slice(0, 10);
      window.location.assign(
        `${element.dataset.createUrl}?date=${encodeURIComponent(selectedDate)}`,
      );
    },
    eventClick(info) {
      info.jsEvent.preventDefault();
      const event = info.event;
      const props = event.extendedProps;
      const heading = document.createElement("h3");
      heading.className = "font-bold";
      heading.textContent = event.title;
      const description = document.createElement("p");
      description.className = "mt-1 text-slate-600";
      description.textContent = [
        props.type,
        props.category,
        props.course,
        props.location,
        event.start?.toLocaleString("id-ID"),
      ].filter(Boolean).join(" · ");
      const editLink = document.createElement("a");
      editLink.className = "mt-2 inline-block font-semibold text-indigo-700";
      editLink.href = event.url;
      editLink.textContent = "Buka detail";
      details.replaceChildren(heading, description, editLink);
      details.classList.remove("hidden");
    },
    eventSourceFailure() {
      details.textContent = "Data kalender gagal dimuat. Muat ulang halaman untuk mencoba kembali.";
      details.classList.remove("hidden");
    },
  });

  calendar.render();
}
