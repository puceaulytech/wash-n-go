import { and, asc, desc, eq, gte, lte, notExists, or, sql } from "drizzle-orm";

import { Booking, Laundromat, Machine, User } from "@db/types.ts";
import { db } from "@db/client.ts";
import { bookings, machines } from "@db/schema.ts";
import { dateToMySQLDatetime } from "@utils/time.ts";

const DEFAULT_MINUTES = 30;

export type AvailabilityCheckConfig = {
    minutes?: number;
    startingFrom?: Date;
    windowEnd?: Date;
};

export async function isMachineAvailable(
    machine: Machine,
    { minutes = DEFAULT_MINUTES, startingFrom = new Date(), windowEnd }:
        AvailabilityCheckConfig = {},
): Promise<boolean> {
    if (!windowEnd) {
        windowEnd = new Date(startingFrom.getTime() + minutes * 60000);
    }

    const bookingList: Booking[] = await db
        .select()
        .from(bookings)
        .where(and(
            eq(bookings.machineId, machine.id),
            or(
                eq(bookings.state, "created"),
                eq(bookings.state, "completed"),
            ),
            lte(bookings.start, dateToMySQLDatetime(windowEnd)),
            gte(bookings.end, dateToMySQLDatetime(startingFrom)),
        ))
        .limit(1);

    return bookingList.length === 0;
}

export async function getAvailablesMachines(
    laundromat: Laundromat,
    minutes = DEFAULT_MINUTES,
): Promise<Machine[]> {
    const now = new Date();
    const windowEnd = new Date(now.getTime() + minutes * 60000);

    const machineList: Machine[] = await db
        .select()
        .from(machines)
        .where(and(
            eq(machines.laundromatId, laundromat.id),
            notExists(
                db.select({ one: sql`1` })
                    .from(bookings)
                    .where(and(
                        eq(bookings.machineId, machines.id),
                        or(
                            eq(bookings.state, "created"),
                            eq(bookings.state, "completed"),
                        ),
                        lte(bookings.start, dateToMySQLDatetime(windowEnd)),
                        gte(bookings.end, dateToMySQLDatetime(now)),
                    )),
            ),
        ));

    return machineList;
}

export async function getUserBookings(user: User) {
    const bookingList = await db.query.bookings.findMany({
        where: eq(bookings.userId, user.id),
        with: {
            machine: true,
        },
        orderBy: [desc(bookings.start)],
    });

    return { user, bookings: bookingList };
}

export async function getUserActiveBookings(
    user: User,
    minutes = 5,
) {
    const now = new Date();
    const windowStart = new Date(now.getTime() + minutes * 60000);

    const bookingList = await db.query.bookings.findMany({
        where: and(
            eq(bookings.userId, user.id),
            lte(bookings.start, dateToMySQLDatetime(windowStart)),
            gte(bookings.start, dateToMySQLDatetime(now)),
        ),
        with: {
            machine: true,
        },
        orderBy: [asc(bookings.start)],
    });

    return { user, activeBookings: bookingList };
}

/*
 * This function takes an ID contrary to other functions above because
 * this is only called from the subscription handler (Fiware) and a non
 * existing machine will just return no booking which is handled the same.
 * Also theoretically a machine can only have a single booking at a time.
 */
export async function getMachineActiveBooking(
    machineId: number,
    minutes = 5,
): Promise<Booking | undefined> {
    const now = new Date();
    const windowStart = new Date(now.getTime() + minutes * 60000);

    const bookingList = await db
        .select()
        .from(bookings)
        .where(and(
            eq(bookings.machineId, machineId),
            lte(bookings.start, dateToMySQLDatetime(windowStart)),
            gte(bookings.start, dateToMySQLDatetime(now)),
        ))
        .limit(1);

    return bookingList[0];
}

export async function getMachineOngoingBooking(
    machineId: number,
): Promise<Booking | undefined> {
    const bookingList = await db
        .select()
        .from(bookings)
        .where(and(
            eq(bookings.machineId, machineId),
            eq(bookings.state, "ongoing"),
        ))
        .limit(1);

    return bookingList[0];
}
