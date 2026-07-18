import * as React from "react";
import * as TabsPrimitive from "@radix-ui/react-tabs";
import { motion } from "framer-motion";

import { cn } from "@/lib/utils";

const Tabs = TabsPrimitive.Root;

// AnimatedTabs component with layoutId animation for tab indicator
interface AnimatedTabsProps {
  defaultValue: string;
  tabs: { value: string; label: string }[];
  children: React.ReactNode;
  className?: string;
  tabsListClassName?: string;
}

function AnimatedTabs({ defaultValue, tabs, children, className, tabsListClassName }: AnimatedTabsProps) {
  const [activeTab, setActiveTab] = React.useState(defaultValue);

  return (
    <Tabs value={activeTab} onValueChange={setActiveTab} className={className}>
      <TabsList className={cn("relative", tabsListClassName)}>
        {tabs.map((tab) => (
          <TabsTrigger
            key={tab.value}
            value={tab.value}
            className="relative z-10"
          >
            {tab.label}
            {activeTab === tab.value && (
              <motion.span
                layoutId="course-tabs-indicator"
                className="absolute inset-0 bg-background rounded-sm shadow-sm -z-10"
                transition={{ type: "spring", stiffness: 350, damping: 30 }}
              />
            )}
          </TabsTrigger>
        ))}
      </TabsList>
      {children}
    </Tabs>
  );
}

const TabsList = React.forwardRef<
  React.ElementRef<typeof TabsPrimitive.List>,
  React.ComponentPropsWithoutRef<typeof TabsPrimitive.List>
>(({ className, ...props }, ref) => (
  <TabsPrimitive.List
    ref={ref}
    className={cn(
      "inline-flex h-10 items-center justify-center rounded-md bg-muted p-1 text-muted-foreground",
      className,
    )}
    {...props}
  />
));
TabsList.displayName = TabsPrimitive.List.displayName;

const TabsTrigger = React.forwardRef<
  React.ElementRef<typeof TabsPrimitive.Trigger>,
  React.ComponentPropsWithoutRef<typeof TabsPrimitive.Trigger>
>(({ className, ...props }, ref) => (
  <TabsPrimitive.Trigger
    ref={ref}
    className={cn(
      "relative inline-flex items-center justify-center whitespace-nowrap rounded-sm px-3 py-1.5 text-sm font-medium ring-offset-background transition-all data-[state=active]:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50",
      className,
    )}
    {...props}
  />
));
TabsTrigger.displayName = TabsPrimitive.Trigger.displayName;

// Animated tab indicator component for use with layoutId
function TabsIndicator({ children, className }: { children: React.ReactNode; className?: string }) {
  return (
    <motion.span
      layoutId="tabs-indicator"
      className={cn("absolute inset-0 bg-background rounded-sm shadow-sm -z-10", className)}
      transition={{ type: "spring", stiffness: 350, damping: 30 }}
    >
      {children}
    </motion.span>
  );
}

const TabsContent = React.forwardRef<
  React.ElementRef<typeof TabsPrimitive.Content>,
  React.ComponentPropsWithoutRef<typeof TabsPrimitive.Content>
>(({ className, ...props }, ref) => (
  <TabsPrimitive.Content
    ref={ref}
    className={cn(
      "mt-2 ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2",
      className,
    )}
    {...props}
  />
));
TabsContent.displayName = TabsPrimitive.Content.displayName;

export { Tabs, TabsList, TabsTrigger, TabsContent, TabsIndicator, AnimatedTabs };
