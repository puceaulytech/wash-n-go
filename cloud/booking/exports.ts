import { and, eq, gt, lt } from "drizzle-orm";

import { Booking, Machine } from "@db/types.ts";
import { db } from "@db/client.ts";
import { bookings } from "@db/schema.ts";
import { dateToMySQLDatetime } from "@utils/time.ts";

export async function isMachineAvailable(
    machine: Machine,
    minutes = 30,
): Promise<boolean> {
    const now = new Date();
    const windowEnd = new Date(now.getTime() + minutes * 60000);

    const bookingList: Booking[] = await db
        .select()
        .from(bookings)
        .where(and(
            eq(bookings.machineId, machine.id),
            lt(bookings.start, dateToMySQLDatetime(windowEnd)),
            gt(bookings.end, dateToMySQLDatetime(now)),
        ))
        .limit(1);

    return bookingList.length === 0;
}
