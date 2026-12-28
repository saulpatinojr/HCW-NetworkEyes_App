"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const icon = (d: string) => (
  <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
    <path d={d} />
  </svg>
);

interface Place {
  href: string;
  /** Another address that belongs to this place. */
  under?: string;
  label: string;
  icon: React.ReactNode;
}

const ENGAGEMENTS: Place = {
  href: "/dashboard",
  under: "/engagements",
  label: "Engagements",
  icon: icon("M4 5h6v6H4zM14 5h6v6h-6zM4 15h6v4H4zM14 15h6v4h-6z"),
};
const AI_ENGINE: Place = {
  href: "/admin/ai-engine",
  label: "AI Engine",
  icon: icon("M7 7h10v10H7zM10 3v4M14 3v4M10 17v4M14 17v4M3 10h4M3 14h4M17 10h4M17 14h4"),
};
const UPDATES: Place = {
  href: "/admin/updates",
  label: "Updates",
  icon: icon("M20 11a8 8 0 1 0-2 6M20 4v7h-7"),
};

/** The app's own places: a bar at the side, and along the foot of a phone. */
export function Places({ isAdmin }: { isAdmin: boolean }) {
  const pathname = usePathname();
  // The AI Engine page is for administrators only; the page checks the role again itself.
  const places = isAdmin ? [ENGAGEMENTS, AI_ENGINE, UPDATES] : [ENGAGEMENTS, UPDATES];

  return (
    <nav className="places" aria-label="Main">
      {/* eslint-disable-next-line @next/next/no-img-element -- a small SVG gains nothing from the image optimizer */}
      <img className="home" src="/logo.svg" alt="" width={64} height={64} />
      <ul>
        {places.map((place) => {
          const here =
            pathname.startsWith(place.href) || (place.under !== undefined && pathname.startsWith(place.under));
          return (
            <li key={place.href}>
              <Link href={place.href} aria-current={here ? "page" : undefined}>
                <span className="mark">{place.icon}</span>
                <span>{place.label}</span>
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
