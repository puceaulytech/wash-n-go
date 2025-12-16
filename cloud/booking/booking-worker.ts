import { and, eq, lt } from "drizzle-orm";

import { db } from "@db/client.ts";
import { bookings } from "@db/schema.ts";
import { dateToMySQLDatetime } from "@utils/time.ts";

const DELAY_MS = 10000;

let intervalId: number | undefined;

export function startBookingWorker() {
    intervalId = setInterval(async () => {
        const windowEnd = new Date();
        windowEnd.setMinutes(windowEnd.getMinutes() + 5);

        await db
            .update(bookings)
            .set({ state: "missed" })
            .where(and(
                eq(bookings.state, "created"),
                lt(bookings.start, dateToMySQLDatetime(windowEnd)),
            ));
    }, DELAY_MS);

    console.log("Booking worker running");
}

export function stopBookingWorker() {
    if (intervalId !== undefined) {
        clearInterval(intervalId);
        intervalId = undefined;
    }
}
