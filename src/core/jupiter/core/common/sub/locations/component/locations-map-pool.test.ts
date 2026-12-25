import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

// Stand-ins for the parts of Google Maps the pool uses.
class FakeMap {
  static built: FakeMap[] = [];
  center: google.maps.LatLngLiteral | undefined;
  zoom: number | undefined;
  fitted: FakeBounds[] = [];
  constructor(
    public host: HTMLElement,
    options: { center: google.maps.LatLngLiteral; zoom: number },
  ) {
    this.center = options.center;
    this.zoom = options.zoom;
    FakeMap.built.push(this);
  }
  getCenter() {
    return this.center;
  }
  setCenter(center: google.maps.LatLngLiteral) {
    this.center = center;
  }
  setZoom(zoom: number) {
    this.zoom = zoom;
  }
  fitBounds(bounds: FakeBounds) {
    this.fitted.push(bounds);
  }
}

class FakeMarker {
  static drawn: FakeMarker[] = [];
  map: unknown;
  clicks: (() => void)[] = [];
  constructor(public options: { map: unknown; title: string; icon?: unknown }) {
    this.map = options.map;
    FakeMarker.drawn.push(this);
  }
  setMap(map: unknown) {
    this.map = map;
  }
  addListener(_event: string, onClick: () => void) {
    this.clicks.push(onClick);
    return { remove: vi.fn() };
  }
}

class FakeBounds {
  points: google.maps.LatLngLiteral[] = [];
  extend(point: google.maps.LatLngLiteral) {
    this.points.push(point);
  }
}

class FakeSize {
  constructor(
    public width: number,
    public height: number,
  ) {}
}

class FakePoint {
  constructor(
    public x: number,
    public y: number,
  ) {}
}

const maps = vi.hoisted(() => ({ failNext: false }));

vi.mock("#/core/common/sub/locations/component/google-maps-loader", () => ({
  loadGoogleMapsLibrary: vi.fn(async (_key: string, library: string) => {
    if (maps.failNext) {
      throw new Error("Blocked key");
    }
    switch (library) {
      case "maps":
        return { Map: FakeMap };
      case "marker":
        return { Marker: FakeMarker };
      default:
        return { LatLngBounds: FakeBounds, Size: FakeSize, Point: FakePoint };
    }
  }),
}));

import {
  borrowLocationsMap,
  type LocationMapMarker,
} from "#/core/common/sub/locations/component/locations-map-pool";

const clearInstanceListeners = vi.fn();

const HOME: LocationMapMarker = {
  id: "1",
  name: "Home",
  latitude: 44.4,
  longitude: 26.1,
  href: "/locations/1",
  isKey: true,
};
const OFFICE: LocationMapMarker = {
  id: "2",
  name: "Office",
  latitude: 44.5,
  longitude: 26.2,
};
const CABIN: LocationMapMarker = {
  id: "3",
  name: "Cabin",
  latitude: 45.6,
  longitude: 25.0,
};

let keys = 0;
function freshKey(): string {
  keys += 1;
  return `test-${keys}`;
}

async function settle(): Promise<void> {
  for (let i = 0; i < 5; i++) {
    await Promise.resolve();
  }
}

function pinsOn(map: FakeMap): FakeMarker[] {
  return FakeMarker.drawn.filter((marker) => marker.map === map);
}

describe("borrowLocationsMap", () => {
  beforeEach(() => {
    FakeMap.built = [];
    FakeMarker.drawn = [];
    maps.failNext = false;
    vi.stubGlobal("google", { maps: { event: { clearInstanceListeners } } });
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("builds a map in the container and frames a single place", async () => {
    const container = document.createElement("div");
    const borrowed = borrowLocationsMap(freshKey(), "key", vi.fn());

    borrowed.attachTo(container);
    borrowed.showMarkers([HOME]);
    await settle();

    const [map] = FakeMap.built;
    expect(FakeMap.built).toHaveLength(1);
    expect(container.firstChild).toBe(map.host);
    expect(pinsOn(map).map((pin) => pin.options.title)).toEqual(["Home"]);
    expect(pinsOn(map)[0].options.icon).toBeDefined();
    expect(map.center).toEqual({ lat: 44.4, lng: 26.1 });
    expect(map.zoom).toBe(10);
  });

  it("fits several places in view, and goes where a pin says when clicked", async () => {
    const onSelectHref = vi.fn();
    const borrowed = borrowLocationsMap(freshKey(), "key", onSelectHref);

    borrowed.showMarkers([HOME, OFFICE]);
    await settle();

    const [map] = FakeMap.built;
    expect(map.fitted).toHaveLength(1);
    expect(map.fitted[0].points).toHaveLength(2);
    const [homePin, officePin] = pinsOn(map);
    expect(officePin.options.icon).toBeUndefined();
    expect(officePin.clicks).toHaveLength(0);
    homePin.clicks[0]();
    expect(onSelectHref).toHaveBeenCalledWith("/locations/1");
  });

  it("draws nothing again for the same places", async () => {
    const borrowed = borrowLocationsMap(freshKey(), "key", vi.fn());

    borrowed.showMarkers([HOME, OFFICE]);
    await settle();
    borrowed.showMarkers([{ ...HOME }, { ...OFFICE }]);
    await settle();

    expect(FakeMarker.drawn).toHaveLength(2);
  });

  it("keeps the reader's camera when a place is added, and reframes for others", async () => {
    const borrowed = borrowLocationsMap(freshKey(), "key", vi.fn());
    borrowed.showMarkers([HOME, OFFICE]);
    await settle();
    const [map] = FakeMap.built;

    borrowed.showMarkers([HOME, OFFICE, CABIN]);
    await settle();
    expect(map.fitted).toHaveLength(1);
    expect(pinsOn(map)).toHaveLength(3);

    borrowed.showMarkers([CABIN]);
    await settle();
    borrowed.showMarkers([
      { ...OFFICE, id: "9" },
      { ...HOME, id: "8" },
    ]);
    await settle();
    expect(map.fitted).toHaveLength(2);
  });

  it("puts the camera back on the places when asked", async () => {
    const borrowed = borrowLocationsMap(freshKey(), "key", vi.fn());
    borrowed.showMarkers([HOME]);
    await settle();
    const [map] = FakeMap.built;
    map.setCenter({ lat: 0, lng: 0 });
    map.setZoom(3);

    borrowed.resetView();
    await settle();

    expect(map.center).toEqual({ lat: 44.4, lng: 26.1 });
    expect(map.zoom).toBe(10);
  });

  it("clears the pins when there are no places", async () => {
    const borrowed = borrowLocationsMap(freshKey(), "key", vi.fn());
    borrowed.showMarkers([HOME]);
    await settle();
    const [map] = FakeMap.built;

    borrowed.showMarkers([]);
    await settle();
    borrowed.resetView();
    await settle();

    expect(pinsOn(map)).toHaveLength(0);
  });

  it("lends the same map again once it is given back", async () => {
    const key = freshKey();
    const first = borrowLocationsMap(key, "key", vi.fn());
    first.attachTo(document.createElement("div"));
    first.showMarkers([HOME]);
    await settle();
    first.giveBack();
    first.giveBack();

    const second = borrowLocationsMap(key, "key", vi.fn());
    const container = document.createElement("div");
    second.attachTo(container);
    second.showMarkers([HOME]);
    await settle();

    expect(FakeMap.built).toHaveLength(1);
    expect(container.firstChild).toBe(FakeMap.built[0].host);
    expect(FakeMarker.drawn).toHaveLength(1);
  });

  it("lends a second map while the first is out", async () => {
    const key = freshKey();
    borrowLocationsMap(key, "key", vi.fn()).showMarkers([HOME]);
    borrowLocationsMap(key, "key", vi.fn()).showMarkers([HOME]);
    await settle();

    expect(FakeMap.built).toHaveLength(2);
  });

  it("keeps only a few maps idle", async () => {
    const key = freshKey();
    const borrowed = [1, 2, 3].map(() => {
      const map = borrowLocationsMap(key, "key", vi.fn());
      map.showMarkers([HOME]);
      return map;
    });
    await settle();
    clearInstanceListeners.mockClear();

    for (const map of borrowed) {
      map.giveBack();
    }

    expect(clearInstanceListeners).toHaveBeenCalledTimes(1);
    expect(clearInstanceListeners).toHaveBeenCalledWith(FakeMap.built[0]);
  });

  it("tries again after a key that fails to load", async () => {
    maps.failNext = true;
    const borrowed = borrowLocationsMap(freshKey(), "key", vi.fn());
    borrowed.attachTo(document.createElement("div"));
    borrowed.showMarkers([HOME]);
    await settle();
    expect(FakeMap.built).toHaveLength(0);

    maps.failNext = false;
    borrowed.showMarkers([OFFICE]);
    await settle();

    expect(FakeMap.built).toHaveLength(1);
    expect(pinsOn(FakeMap.built[0]).map((pin) => pin.options.title)).toEqual([
      "Office",
    ]);
  });
});
