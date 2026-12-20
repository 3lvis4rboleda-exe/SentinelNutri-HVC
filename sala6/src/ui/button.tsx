import type { ComponentProps } from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 rounded-lg min-h-11 px-4 font-semibold transition-colors disabled:opacity-50 disabled:cursor-not-allowed",
  {
    variants: {
      variant: {
        default: "bg-[#165fb5] text-white hover:bg-[#124887]",
        outline:
          "bg-white text-[#164276] border border-[#758aa5] hover:bg-blue-50",
        ghost: "text-[#145291] hover:bg-blue-50",
      },
    },
    defaultVariants: { variant: "default" },
  },
);
export function Button({
  asChild = false,
  variant,
  className,
  ...props
}: ComponentProps<"button"> &
  VariantProps<typeof buttonVariants> & { asChild?: boolean }) {
  const Comp = asChild ? Slot : "button";
  return (
    <Comp
      data-slot="button"
      className={buttonVariants({ variant, className })}
      {...props}
    />
  );
}
