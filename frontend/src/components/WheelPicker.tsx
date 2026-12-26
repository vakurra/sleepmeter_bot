import { forwardRef, type UIEvent } from "react";
import styles from "../styles/WheelPicker.module.css";

export const WHEEL_ITEM_HEIGHT = 44;

interface WheelPickerProps {
  values: readonly string[];
  selectedIndex: number;
  onChange: (index: number) => void;
  className?: string;
}

export const WheelPicker = forwardRef<HTMLDivElement, WheelPickerProps>(
  function WheelPicker({ values, selectedIndex, onChange, className }, ref) {
    const updateSelection = (event: UIEvent<HTMLDivElement>) => {
      const next = Math.min(
        values.length - 1,
        Math.max(0, Math.round(event.currentTarget.scrollTop / WHEEL_ITEM_HEIGHT)),
      );
      onChange(next);
    };

    return (
      <div
        className={`${styles.wheel} ${className ?? ""}`}
        ref={ref}
        onScroll={updateSelection}
      >
        {values.map((value, index) => {
          const distance = Math.abs(index - selectedIndex);
          const itemClassName = [
            styles.wheelItem,
            distance === 0
              ? styles.wheelItemSelected
              : distance === 1
                ? styles.wheelItemNear
                : "",
          ].join(" ");

          return (
            <div className={itemClassName} key={`${value}-${index}`}>
              {value}
            </div>
          );
        })}
      </div>
    );
  },
);
