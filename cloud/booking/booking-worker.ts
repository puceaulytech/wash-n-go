import { and, eq, gte, inArray, lt, lte, notInArray, sql } from "drizzle-orm";

import { db } from "@db/client.ts";
import { bookings, laundromats, machines, users } from "@db/schema.ts";
import { dateToMySQLDatetime } from "@utils/time.ts";
import { lockMachine } from "@fiware";

const DELAY_MS = 10000;

let intervalId: number | undefined;

const LOCK_WINDOW_MS = 5 * 60 * 1000; // 5 minutes
const LOCK_CHECK_INTERVAL_MS = 10000;

const lockedMachines = new Set<number>(); // machineId buffer

let lockIntervalId: number | undefined;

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

    lockIntervalId = setInterval(async () => {
        const now = new Date();
        const windowEnd = new Date(now.getTime() + LOCK_WINDOW_MS);

        try {
            const rows = await db
                .select({
                    bookingId: bookings.id,
                    machine: machines,
                    laundromat: laundromats,
                })
                .from(bookings)
                .innerJoin(machines, eq(bookings.machineId, machines.id))
                .innerJoin(
                    laundromats,
                    eq(machines.laundromatId, laundromats.id),
                )
                .where(and(
                    eq(bookings.state, "created"),
                    gte(bookings.start, dateToMySQLDatetime(now)),
                    lte(bookings.start, dateToMySQLDatetime(windowEnd)),
                    lockedMachines.size > 0
                        ? notInArray(machines.id, [...lockedMachines])
                        : undefined,
                ));

            for (const row of rows) {
                try {
                    await lockMachine(row.machine, row.laundromat);
                    lockedMachines.add(row.machine.id);
                } catch (err) {
                    console.error(
                        `Failed to lock machine ${row.machine.id}`,
                        err,
                    );
                }
            }
        } catch (err) {
            console.error("Error in Booking lock worker loop", err);
        }
    }, LOCK_CHECK_INTERVAL_MS);

    console.log("Booking worker running");
}

export function stopBookingWorker() {
    if (intervalId !== undefined) {
        clearInterval(intervalId);
        intervalId = undefined;
    }
    if (lockIntervalId !== undefined) {
        clearInterval(lockIntervalId);
        lockIntervalId = undefined;
    }
}
