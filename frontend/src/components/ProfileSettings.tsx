import { useEffect, useRef, useState } from "react";
import { updateProfile } from "../shared/api/client";
import { formatUtcOffset } from "../shared/lib/format";
import type { Profile } from "../types/api";
import styles from "../styles/ProfileSettings.module.css";
import appStyles from "../styles/App.module.css";
import { TimePicker } from "./TimePicker";
import { StatusMessage } from "./StatusMessage";

interface ProfileSettingsProps {
  profile: Profile;
  onReload: () => Promise<void>;
}

export function ProfileSettings({ profile, onReload }: ProfileSettingsProps) {
  const [timezoneOpen, setTimezoneOpen] = useState(false);
  const [timePickerOpen, setTimePickerOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState(false);
  const [utcOffset, setUtcOffset] = useState(profile.utc_offset);
  const [notificationsEnabled, setNotificationsEnabled] = useState(
    profile.notifications_enabled,
  );
  const dropdownRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setUtcOffset(profile.utc_offset);
  }, [profile.utc_offset]);

  useEffect(() => {
    setNotificationsEnabled(profile.notifications_enabled);
  }, [profile.notifications_enabled]);

  useEffect(() => {
    const closeOutside = (event: MouseEvent) => {
      if (!dropdownRef.current?.contains(event.target as Node)) setTimezoneOpen(false);
    };
    document.addEventListener("click", closeOutside);
    return () => document.removeEventListener("click", closeOutside);
  }, []);

  const save = async (data: Parameters<typeof updateProfile>[0]): Promise<boolean> => {
    setSaveError(false);
    setSaving(true);
    try {
      await updateProfile(data);
      await onReload();
      return true;
    } catch {
      setSaveError(true);
      return false;
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className={styles.profileSettings}>
      {saveError && <StatusMessage message="Не удалось сохранить настройки." />}
      <div className={styles.settingRow} ref={dropdownRef}>
        <span className={styles.settingName}>Часовой пояс</span>
        <button
          className={styles.settingDropdown}
          type="button"
          onClick={(event) => {
            event.stopPropagation();
            setTimezoneOpen((current) => !current);
          }}
        >
          {formatUtcOffset(utcOffset)}
        </button>
        {timezoneOpen && (
          <div className={`${styles.dropdown} ${appStyles.glass}`}>
            <div className={styles.dropdownContent}>
              {Array.from({ length: 19 }, (_, index) => index - 6).map((offset) => (
                <button
                  className={`${styles.dropdownItem} ${offset === utcOffset ? styles.selected : ""}`}
                  key={offset}
                  type="button"
                  onClick={() => {
                    setTimezoneOpen(false);
                    setUtcOffset(offset);
                    void save({ utc_offset: offset }).then((success) => {
                      if (!success) {
                        setUtcOffset(profile.utc_offset);
                      }
                    });
                  }}
                >
                  {formatUtcOffset(offset)}
                </button>
              ))}
            </div>
          </div>
        )}
      </div>

      <div className={styles.settingRow}>
        <span className={styles.settingName}>Время уведомлений</span>
        <button className={styles.settingDropdown} type="button" onClick={() => setTimePickerOpen(true)}>
          {profile.reminder_time}
        </button>
      </div>

      <div className={styles.settingRow}>
        <span className={styles.settingName}>Уведомления</span>
        <label className={styles.switch}>
          <input
            checked={notificationsEnabled}
            disabled={saving}
            type="checkbox"
            onChange={(event) => {
              const nextValue = event.target.checked;
              setNotificationsEnabled(nextValue);
              void save({ notifications_enabled: nextValue }).then((success) => {
                if (!success) {
                  setNotificationsEnabled(profile.notifications_enabled);
                }
              });
            }}
          />
          <span className={styles.slider} />
        </label>
      </div>

      <TimePicker
        value={profile.reminder_time}
        open={timePickerOpen}
        onClose={() => setTimePickerOpen(false)}
        onSave={(reminder_time) => save({ reminder_time })}
      />
    </div>
  );
}
