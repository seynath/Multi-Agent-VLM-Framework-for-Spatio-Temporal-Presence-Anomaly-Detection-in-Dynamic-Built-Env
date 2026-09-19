import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";

import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center rounded-sm border px-1.5 py-0.5 text-[11px] font-medium font-mono tracking-tight",
  {
    variants: {
      variant: {
        default: "border-transparent bg-secondary text-secondary-foreground",
        alert: "border-transparent bg-destructive text-destructive-foreground",
        review: "border-transparent bg-amber text-amber-foreground",
        ok: "border-transparent bg-emerald-900/70 text-emerald-100",
        outline: "text-foreground",
        skip: "border-border bg-muted text-muted-foreground",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  },
);

export interface BadgeProps extends React.HTMLAttributes<HTMLDivElement>, VariantProps<typeof badgeVariants> {}

function Badge({ className, variant, ...props }: BadgeProps) {
  return <div className={cn(badgeVariants({ variant }), className)} {...props} />;
}

export { Badge, badgeVariants };
