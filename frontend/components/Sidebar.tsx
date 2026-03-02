"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";
import {
  FolderKanban,
  Archive,
  BookOpen,
  Wrench,
  Calculator,
} from "lucide-react";

const nav = [
  { href: "/projekty", label: "Moje Projekty", icon: FolderKanban },
  { href: "/stash",    label: "Mój Stash",     icon: Archive },
  { href: "/katalog",  label: "Katalog włóczek",icon: BookOpen },
  { href: "/druty",    label: "Moje Druty",     icon: Wrench },
  { href: "/kalkulator",label: "Kalkulator",    icon: Calculator },
];

export default function Sidebar() {
  const path = usePathname();
  return (
    <aside className="flex w-56 flex-col gap-1 border-r bg-muted/40 p-4">
      <span className="mb-4 text-lg font-bold tracking-tight">🧶 Knitting Helper</span>
      {nav.map(({ href, label, icon: Icon }) => (
        <Link
          key={href}
          href={href}
          className={cn(
            "flex items-center gap-2 rounded-md px-3 py-2 text-sm font-medium transition-colors",
            path.startsWith(href)
              ? "bg-primary text-primary-foreground"
              : "hover:bg-accent hover:text-accent-foreground"
          )}
        >
          <Icon className="h-4 w-4" />
          {label}
        </Link>
      ))}
    </aside>
  );
}
