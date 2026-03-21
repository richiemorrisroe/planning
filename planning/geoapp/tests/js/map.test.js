const {
  getCookie,
  computeClusterRadius,
  buildClusterIconHtml,
  buildPopupContent,
  buildPointsUrl,
  drawApplicationPoints,
} = require('../../static/geoapp/js/map');

describe('getCookie', () => {
  beforeEach(() => {
    Object.defineProperty(document, 'cookie', {
      writable: true,
      value: '',
    });
  });

  test('returns null when cookie not present', () => {
    document.cookie = 'other=value';
    expect(getCookie('csrftoken')).toBeNull();
  });

  test('returns correct value when cookie exists', () => {
    document.cookie = 'csrftoken=abc123; other=value';
    expect(getCookie('csrftoken')).toBe('abc123');
  });

  test('handles URL-encoded values', () => {
    document.cookie = 'csrftoken=hello%20world';
    expect(getCookie('csrftoken')).toBe('hello world');
  });
});

describe('computeClusterRadius', () => {
  test('returns minimum 12 for count=0', () => {
    expect(computeClusterRadius(0)).toBe(12);
  });

  test('returns maximum 40 for very large count', () => {
    expect(computeClusterRadius(1e15)).toBe(40);
  });

  test('returns expected value for count=26', () => {
    const result = computeClusterRadius(26);
    // log2(27) * 6 ≈ 28.8
    expect(result).toBeGreaterThan(12);
    expect(result).toBeLessThan(40);
    expect(result).toBeCloseTo(Math.log2(27) * 6, 5);
  });
});

describe('buildClusterIconHtml', () => {
  test('contains the count number', () => {
    const html = buildClusterIconHtml(42, 50);
    expect(html).toContain('42');
  });

  test('uses the provided size dimensions', () => {
    const html = buildClusterIconHtml(10, 60);
    expect(html).toContain('width:60px');
    expect(html).toContain('height:60px');
  });
});

describe('buildPopupContent', () => {
  const point = {
    pk: 99,
    ApplicationNumber: 'AN-001',
    ApplicationStatus: 'Approved',
    DevelopmentAddress: '123 Main St',
    is_saved: false,
  };

  test('includes application number and address', () => {
    const html = buildPopupContent(point, false);
    expect(html).toContain('AN-001');
    expect(html).toContain('123 Main St');
  });

  test('omits Save button when not authenticated', () => {
    const html = buildPopupContent(point, false);
    expect(html).not.toContain('toggleSave');
  });

  test('includes Save button when authenticated and not saved', () => {
    const html = buildPopupContent(point, true);
    expect(html).toContain('toggleSave');
    expect(html).toContain('Save');
    expect(html).toContain('btn-primary');
  });

  test('includes Unsave button when authenticated and already saved', () => {
    const savedPoint = { ...point, is_saved: true };
    const html = buildPopupContent(savedPoint, true);
    expect(html).toContain('Unsave');
    expect(html).toContain('btn-secondary');
  });
});

describe('buildPointsUrl', () => {
  test('builds correct URL from bounds object', () => {
    const url = buildPointsUrl({ north: 53.5, south: 53.0, east: -7.5, west: -8.0, zoom: 10 });
    expect(url).toBe('/api/points?north=53.5&south=53&east=-7.5&west=-8&zoom=10');
  });

  test('preserves negative coordinate values', () => {
    const url = buildPointsUrl({ north: 54, south: 53, east: -6, west: -10, zoom: 7 });
    expect(url).toContain('east=-6');
    expect(url).toContain('west=-10');
  });
});

describe('drawApplicationPoints', () => {
  let mockMarkers, mockClusterLayer, mockMarker, mockL;

  beforeEach(() => {
    mockMarker = {
      bindPopup: jest.fn().mockReturnThis(),
      addTo: jest.fn().mockReturnThis(),
    };
    mockMarkers = { clearLayers: jest.fn(), addLayer: jest.fn() };
    mockClusterLayer = { clearLayers: jest.fn(), addLayer: jest.fn() };
    mockL = {
      divIcon: jest.fn(() => ({})),
      marker: jest.fn(() => mockMarker),
      circleMarker: jest.fn(() => mockMarker),
    };
  });

  const makeDeps = (isAuthenticated = false) => ({
    markers: mockMarkers,
    clusterLayer: mockClusterLayer,
    L: mockL,
    isAuthenticated,
  });

  test('clears both layers before drawing', () => {
    drawApplicationPoints([], 'red', makeDeps());
    expect(mockMarkers.clearLayers).toHaveBeenCalledTimes(1);
    expect(mockClusterLayer.clearLayers).toHaveBeenCalledTimes(1);
  });

  test('adds cluster point to clusterLayer using L.marker', () => {
    const points = [{ is_cluster: true, count: 5, latitude: 53.0, longitude: -8.0 }];
    drawApplicationPoints(points, 'red', makeDeps());
    expect(mockL.marker).toHaveBeenCalledTimes(1);
    expect(mockMarker.addTo).toHaveBeenCalledWith(mockClusterLayer);
    expect(mockMarkers.addLayer).not.toHaveBeenCalled();
  });

  test('adds individual point to markers using L.circleMarker', () => {
    const points = [{
      is_cluster: false, pk: 1,
      ApplicationNumber: 'AN-001', ApplicationStatus: 'Pending',
      DevelopmentAddress: '1 Road', is_saved: false,
      latitude: 53.0, longitude: -8.0,
    }];
    drawApplicationPoints(points, 'red', makeDeps());
    expect(mockL.circleMarker).toHaveBeenCalledTimes(1);
    expect(mockMarkers.addLayer).toHaveBeenCalledWith(mockMarker);
    expect(mockL.marker).not.toHaveBeenCalled();
  });
});
