export function dateToMySQLDatetime(date: Date): string {
    // Swedish locale has the correct format and timezone
    return date.toLocaleString("sv-SE", {
        timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone,
    });
}
