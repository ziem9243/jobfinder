document.addEventListener("DOMContentLoaded", function () {
  // Make sure map container and data exist
  const mapContainer = document.getElementById("main-map");
  if (!mapContainer || !window.MAP_DATA) {
    return;
  }

  const { startLat, startLon, hasUserLocation, jobs } = window.MAP_DATA;

  // Default center if we don't have user location
  const defaultLat = 39.5;   // US-ish center
  const defaultLon = -98.35;

  const centerLat =
    hasUserLocation && startLat ? parseFloat(startLat) : defaultLat;
  const centerLon =
    hasUserLocation && startLon ? parseFloat(startLon) : defaultLon;

  // Init the map
  const map = L.map("main-map").setView([centerLat, centerLon], 4);

  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution:
      '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
  }).addTo(map);

  // User location marker
  if (hasUserLocation && startLat && startLon) {
    L.marker([parseFloat(startLat), parseFloat(startLon)], {
      title: "Your Location",
    })
      .addTo(map)
      .bindPopup("Your location");
  }


  const bounds = [];

  jobs.forEach((job) => {
    if (job.latitude != null && job.longitude != null) {
      const lat = parseFloat(job.latitude);
      const lon = parseFloat(job.longitude);

      const marker = L.marker([lat, lon]).addTo(map);

      const title = job.title || "Job";
      const location = job.location || "—";
      const description = job.description || "";

      const minSalary = job.min_salary;
      const maxSalary = job.max_salary;
      let salaryText = "—";
      if (minSalary || maxSalary) {
        const min = minSalary != null ? minSalary : 0;
        const max = maxSalary != null ? maxSalary : 0;
        salaryText = `$${min} – $${max}`;
      }
      const remoteVal = job.remote;
      const remoteText =
        typeof remoteVal === "boolean"
          ? (remoteVal ? "Yes" : "No")
          : (remoteVal || "");

      const visaVal = job.visa_sponsorship;
      const visaText =
        typeof visaVal === "boolean"
          ? (visaVal ? "Yes" : "No")
          : (visaVal || "");

      // distance (if provided)
      const distanceKm =
        job.distance_km != null ? Number(job.distance_km).toFixed(1) : null;
      const distanceMiles =
        job.distance_miles != null ? Number(job.distance_miles).toFixed(1) : null;

      // skills: expect either an array of names or objects with .name
      let skillsHtml = "";
      if (Array.isArray(job.skills) && job.skills.length > 0) {
        skillsHtml = job.skills
          .map(s => {
            const name = typeof s === "string" ? s : (s.name || "");
            return name
              ? `<span class="badge text-bg-secondary me-1">${name}</span>`
              : "";
          })
          .join(" ");
      }

      // helper: roughly mimic truncatewords:25
      function truncateWords(str, maxWords) {
        const words = str.split(/\s+/);
        if (words.length <= maxWords) return str;
        return words.slice(0, maxWords).join(" ") + "…";
      }
      const shortDescription = description
        ? truncateWords(description, 25)
        : "";


      const popupHtml = `
        <div class="job-popup">
          <h6 class="mb-1">${title}</h6>
          ${
            shortDescription
              ? `<p class="mb-1 small">${shortDescription}</p>`
              : ""
          }
          <ul class="list-unstyled small mb-0">
            ${
              skillsHtml
                ? `<li><strong>Skills:</strong> ${skillsHtml}</li>`
                : ""
            }
            <li><strong>Location:</strong> ${location}</li>
            <li><strong>Salary:</strong> ${salaryText}</li>
            ${
              remoteText
                ? `<li><strong>Remote:</strong> ${remoteText}</li>`
                : ""
            }
            ${
              visaText
                ? `<li><strong>Visa Sponsorship:</strong> ${visaText}</li>`
                : ""
            }
            ${
              distanceKm || distanceMiles
                ? `<li><strong>Distance:</strong>
                     ${distanceKm ? `${distanceKm} km` : ""}
                     ${distanceMiles ? ` (${distanceMiles} miles)` : ""}
                   </li>`
                : ""
            }
          </ul>
          <div class="mt-2 text-end">
            <button
              type="button"
              class="btn btn-success btn-sm job-apply-btn"
              data-job-title="${title}"
              data-apply-url="${job.apply_url || ""}"
            >
              Apply
            </button>
          </div>
        </div>
      `;

      marker.bindPopup(popupHtml);

      // When popup opens, hook up the Apply button to the global modal
      marker.on("popupopen", (e) => {
        const popupEl = e.popup.getElement();
        if (!popupEl) return;
        const btn = popupEl.querySelector(".job-apply-btn");
        if (!btn) return;

        btn.addEventListener("click", () => {
          const jobTitle = btn.getAttribute("data-job-title") || title;
          const applyUrl =
            btn.getAttribute("data-apply-url") || job.apply_url || null;

          if (window.openApplyModal && applyUrl) {
            window.openApplyModal(jobTitle, applyUrl);
          } else if (applyUrl) {
            // Fallback: just navigate (won't include note)
            window.location.href = applyUrl;
          }
        });
      });




      bounds.push([lat, lon]);
    }
  });

  // If we have job markers, fit the map to them
  if (bounds.length > 0) {
    map.fitBounds(bounds, { padding: [30, 30] });
  }
});
