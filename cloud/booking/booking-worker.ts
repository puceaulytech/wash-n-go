import { and, eq, inArray, lt, sql } from "drizzle-orm";

import { db } from "@db/client.ts";
import { bookings, users } from "@db/schema.ts";
import { dateToMySQLDatetime } from "@utils/time.ts";

const DELAY_MS = 10000;

let intervalId: number | undefined;

export function startBookingWorker() {
    intervalId = setInterval(async () => {
        const now = new Date();

        try {
            await db.transaction(async (tx) => {
                const missedBookings = await tx
                    .selectDistinct({
                        userId: bookings.userId,
                        bookingId: bookings.id,
                    })
                    .from(bookings)
                    .where(and(
                        eq(bookings.state, "created"),
                        lt(bookings.start, dateToMySQLDatetime(now)),
                    ));

                if (missedBookings.length === 0) return [];

                await tx
                    .update(bookings)
                    .set({ state: "missed" })
                    .where(inArray(
                        bookings.id,
                        missedBookings.map((b) => b.bookingId),
                    ));

                const userIds = missedBookings
                    .map((b) => b.userId)
                    .filter((id): id is number => id != null);

                if (userIds.length > 0) {
                    await tx
                        .update(users)
                        .set({
                            score: sql`GREATEST(${users.score} - 1, 0)`,
                        })
                        .where(inArray(users.id, userIds));
                }

                return missedBookings;
            });
        } catch (_) {
            console.error("Error in Booking worker loop");
        }
    }, DELAY_MS);

    console.log("Booking worker running");
}

export function stopBookingWorker() {
    if (intervalId !== undefined) {
        clearInterval(intervalId);
        intervalId = undefined;
    }
}
