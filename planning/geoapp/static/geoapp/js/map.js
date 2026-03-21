(function(global) {
  'use strict';

  function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
      const cookies = document.cookie.split(';');
      for (let i = 0; i < cookies.length; i++) {
        const cookie = cookies[i].trim();
        if (cookie.substring(0, name.length + 1) === (name + '=')) {
          cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
          break;
        }
      }
    }
    return cookieValue;
  }

  function computeClusterRadius(count) {
    return Math.max(12, Math.min(40, Math.log2(count + 1) * 6));
  }

  function buildClusterIconHtml(count, size) {
    return `<div style="` +
      `width:${size}px;height:${size}px;` +
      `border-radius:50%;` +
      `background:rgba(51,136,255,0.6);` +
      `border:2px solid #3388ff;` +
      `display:flex;align-items:center;justify-content:center;` +
      `font-size:11px;font-weight:bold;color:#fff;` +
      `text-shadow:0 0 2px #000;` +
      `">${count}</div>`;
  }

  function buildPopupContent(point, isAuthenticated) {
    let content =
      `<strong>Application:</strong> ${point.ApplicationNumber}<br/>` +
      `<strong>Status:</strong> ${point.ApplicationStatus}<br/>` +
      `<strong>Address:</strong> ${point.DevelopmentAddress}<br/>` +
      `<a href="/application/${point.pk}/" target="_blank" class="btn btn-sm btn-outline-primary mt-2">View Details</a>`;

    if (isAuthenticated) {
      const buttonText = point.is_saved ? 'Unsave' : 'Save';
      const buttonClass = point.is_saved ? 'btn-secondary' : 'btn-primary';
      content += `<br/><button onclick="MapApp.toggleSave(${point.pk}, this)" class="btn btn-sm ${buttonClass} mt-1">${buttonText}</button>`;
    }
    return content;
  }

  function buildPointsUrl(bounds) {
    return `/api/points?north=${bounds.north}&south=${bounds.south}` +
      `&east=${bounds.east}&west=${bounds.west}&zoom=${bounds.zoom}`;
  }

  // deps = { markers, clusterLayer, L, isAuthenticated }
  function drawApplicationPoints(points, color, deps) {
    if (color === undefined) color = 'red';
    deps.markers.clearLayers();
    deps.clusterLayer.clearLayers();
    points.forEach(function(point) {
      if (point.is_cluster) {
        const radius = computeClusterRadius(point.count);
        const size = radius * 2;
        const icon = deps.L.divIcon({
          className: '',
          html: buildClusterIconHtml(point.count, size),
          iconSize: [size, size],
          iconAnchor: [radius, radius],
        });
        deps.L.marker([point.latitude, point.longitude], { icon })
          .bindPopup(`<strong>${point.count}</strong> planning applications`)
          .addTo(deps.clusterLayer);
      } else {
        const popupContent = buildPopupContent(point, deps.isAuthenticated);
        const marker = deps.L.circleMarker([point.latitude, point.longitude], {
          radius: 3,
          color: color
        }).bindPopup(popupContent);
        deps.markers.addLayer(marker);
      }
    });
  }

  async function toggleSave(pk, button, csrftoken) {
    const url = `/api/save_application/${pk}/`;
    try {
      const response = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrftoken,
        },
      });
      const data = await response.json();
      if (response.ok && data.status === 'ok') {
        button.textContent = data.saved ? 'Unsave' : 'Save';
        if (data.saved) {
          button.classList.remove('btn-primary');
          button.classList.add('btn-secondary');
        } else {
          button.classList.remove('btn-secondary');
          button.classList.add('btn-primary');
        }
      } else {
        alert('Failed to save application.');
      }
    } catch (error) {
      console.error('Save failed:', error);
      alert('An error occurred while saving.');
    }
  }

  // config = { isAuthenticated, csrftoken, homeLocation }
  function init(config) {
    const isAuthenticated = config.isAuthenticated;
    const csrftoken = config.csrftoken;
    let homeLocation = config.homeLocation;

    // Expose toggleSave with csrftoken captured
    api.toggleSave = function(pk, button) {
      return toggleSave(pk, button, csrftoken);
    };

    const map = L.map('map').setView([53.4129, -8.2439], 7);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      referrerPolicy: 'strict-origin-when-cross-origin'
    }).addTo(map);

    const setHomeBtn = document.getElementById('set-home-btn');
    const findNearbyBtn = document.getElementById('find-nearby-btn');
    let homeMarker = null;
    let homeCircle = null;

    const markers = L.markerClusterGroup({
      disableClusteringAtZoom: 16,
      spiderfyOnMaxZoom: true,
      maxClusterRadius: 50
    }).addTo(map);

    const clusterLayer = L.layerGroup().addTo(map);
    const deps = { markers, clusterLayer, L, isAuthenticated };

    if (isAuthenticated) {
      if (homeLocation) {
        homeMarker = L.marker([homeLocation.lat, homeLocation.lon])
          .addTo(map)
          .bindPopup('Your home location');
      }

      if (setHomeBtn) {
        setHomeBtn.addEventListener('click', function() {
          alert('Click on the map to set your home location.');
          map.getContainer().style.cursor = 'crosshair';
          map.once('click', async function(e) {
            map.getContainer().style.cursor = '';
            const lat = e.latlng.lat;
            const lng = e.latlng.lng;
            try {
              const response = await fetch('/api/set_home_location/', {
                method: 'POST',
                headers: {
                  'Content-Type': 'application/json',
                  'X-CSRFToken': csrftoken,
                },
                body: JSON.stringify({ lat: lat, lon: lng }),
              });
              if (response.ok) {
                if (homeMarker) {
                  map.removeLayer(homeMarker);
                }
                homeLocation = { lat: lat, lon: lng };
                homeMarker = L.marker([lat, lng]).addTo(map).bindPopup('Your home location').openPopup();
                alert('Home location saved!');
              } else {
                alert('Failed to save home location.');
              }
            } catch (error) {
              console.error('Set home location failed:', error);
              alert('An error occurred.');
            }
          });
        });
      }

      if (findNearbyBtn) {
        findNearbyBtn.addEventListener('click', async function() {
          if (!homeLocation) {
            alert('Please set your home location first.');
            return;
          }
          try {
            const response = await fetch('/api/get_nearby_applications/');
            const data = await response.json();
            if (response.ok) {
              if (homeCircle) {
                map.removeLayer(homeCircle);
              }
              homeCircle = L.circle([homeLocation.lat, homeLocation.lon], { radius: 1000 }).addTo(map);
              map.fitBounds(homeCircle.getBounds());
              drawApplicationPoints(data, 'blue', deps);
              if (data.length === 0) {
                alert('No applications found within 1km of your home location.');
              }
            } else {
              alert(`Error: ${data.error}`);
            }
          } catch (error) {
            console.error('Find nearby failed:', error);
            alert('An error occurred.');
          }
        });
      }
    }

    const searchInput = document.getElementById('search-input');
    const searchButton = document.getElementById('search-button');

    async function performSearch() {
      const query = searchInput.value;
      if (!query) {
        alert('Please enter a location.');
        return;
      }
      const url = `/api/geocode/?q=${encodeURIComponent(query)}`;
      try {
        const response = await fetch(url);
        const data = await response.json();
        if (response.ok) {
          map.setView([data.lat, data.lon], 14);
        } else {
          alert(`Error: ${data.error}`);
        }
      } catch (error) {
        console.error('Search failed:', error);
        alert('An error occurred while searching.');
      }
    }

    searchButton.addEventListener('click', performSearch);
    searchInput.addEventListener('keypress', function(e) {
      if (e.key === 'Enter') {
        performSearch();
      }
    });

    map.on('moveend', async function() {
      const bounds = map.getBounds();
      const zoom = map.getZoom();
      const url = buildPointsUrl({
        north: bounds.getNorth(),
        south: bounds.getSouth(),
        east: bounds.getEast(),
        west: bounds.getWest(),
        zoom: zoom
      });
      const response = await fetch(url);
      const data = await response.json();
      drawApplicationPoints(data, 'red', deps);
    });

    setTimeout(function() {
      map.invalidateSize();
    }, 100);

    window.addEventListener('resize', function() {
      map.invalidateSize();
    });
  }

  const api = {
    getCookie,
    computeClusterRadius,
    buildClusterIconHtml,
    buildPopupContent,
    buildPointsUrl,
    drawApplicationPoints,
    init,
  };

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  } else {
    global.MapApp = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this);
