# Laundry Management API

This API provides functionality for managing users, laundromats, machines, and bookings.

---

## Table of Contents

* [Users](#users)
* [Laundromats](#laundromats)
* [Machines](#machines)
* [Bookings](#bookings)

---

## Users

### Get all users

**GET** `/api/users/`

**Response:**

```json
[
  {
    "id": 1,
    "name": "John Doe",
    "email": "john@example.com",
    "isAdmin": false,
    "score": 3.0
  }
]
```

---

### Create a new user

**POST** `/api/users/`

**Request Body:**

```json
{
  "name": "John Doe",
  "email": "john@example.com",
  "isAdmin": true
}
```

**Response:**

```json
{
  "id": 1,
  "name": "John Doe",
  "email": "john@example.com",
  "isAdmin": true,
  "score": 3.0
}
```

---

### Get user by ID

**GET** `/api/users/:id`

**Response:**

```json
{
  "id": 1,
  "name": "John Doe",
  "email": "john@example.com",
  "isAdmin": false,
  "score": 3.0
}
```

---

### Update user

**PUT** `/api/users/:id`

**Request Body:**

```json
{
  "name": "Jane Doe",
  "email": "jane@example.com",
  "isAdmin": true,
  "score": 3.0
}
```

**Response:**

```json
{
  "id": 1,
  "name": "Jane Doe",
  "email": "jane@example.com",
  "isAdmin": true,
  "score": 3.0
}
```

---

### Delete user

**DELETE** `/api/users/:id`

**Response:**

```json
{
  "id": 1,
  "name": "John Doe",
  "email": "john@example.com",
  "isAdmin": false,
  "score": 3.0
}
```

---

### Get active bookings for user

**GET** `/api/users/:id/bookings/active`

**Response:**

```json
[
  {
    "id": 101,
    "userId": 1,
    "machineId": 5,
    "start": "2026-01-01 10:00:00",
    "end": "2026-01-01 11:00:00"
  }
]
```

---

## Laundromats

### Get all laundromats

**GET** `/api/laundromats/`

**Response:**

```json
[
  {
    "id": 1,
    "name": "Downtown Laundry",
    "address": "123 Main St",
    "fiwareRegistered": true
  }
]
```

---

### Create a new laundromat

**POST** `/api/laundromats/`

**Request Body:**

```json
{
  "name": "Downtown Laundry",
  "address": "123 Main St",
  "apiKey": "secret-key"
}
```

**Response:**

```json
{
  "id": 1,
  "name": "Downtown Laundry",
  "address": "123 Main St",
  "fiwareRegistered": true
}
```

---

### Get laundromat by ID

**GET** `/api/laundromats/:id`

**Response:**

```json
{
  "id": 1,
  "name": "Downtown Laundry",
  "address": "123 Main St",
  "machines": [
    {
      "id": 5,
      "type": "washing",
      "laundromatId": 1,
      "cyclePrice": 5.0,
      "fiwareRegistered": true
    }
  ]
}
```

---

### Update laundromat

**PUT** `/api/laundromats/:id`

**Request Body:**

```json
{
  "name": "Uptown Laundry",
  "address": "456 Elm St"
}
```

**Response:**

```json
{
  "id": 1,
  "name": "Uptown Laundry",
  "address": "456 Elm St",
  "fiwareRegistered": true
}
```

---

### Delete laundromat

**DELETE** `/api/laundromats/:id`

**Response:**

```json
{
  "id": 1,
  "name": "Downtown Laundry",
  "address": "123 Main St",
  "fiwareRegistered": true
}
```

---

### Get available machines for laundromat

**GET** `/api/laundromats/:id/machines/available`

**Response:**

```json
{
  "machines": [
    {
      "id": 5,
      "type": "washing",
      "laundromatId": 1,
      "cyclePrice": 5.0,
      "fiwareRegistered": true
    }
  ]
}
```

---

### Get machine availability for a specific day

**GET** `/api/laundromats/:id/machines/available/:day`

**URL Parameters:**

* `id` – Laundromat ID
* `day` – Date in `YYYY-MM-DD` format

**Response:**

```json
{
  "washing": {
    "switchPoints": [
      "00:00:00",
      "08:00:00",
      "09:30:00",
      "11:00:00",
      "23:59:59"
    ],
    "availability": [
      [1, 4, 5],
      [1, 5],
      [1, 4, 5],
      [1, 2, 4, 5]
    ]
  },
  "drying": {
    "switchPoints": [
      "00:00:00",
      "23:59:59"
    ],
    "availability": [
      [3]
    ]
  },
}
```

* `switchPoints` – key times when bookings start or end
* `availability` – ids of machines available between each consecutive switch point

---

## Machines

### Get all machines

**GET** `/api/machines/`

**Response:**

```json
[
  {
    "id": 5,
    "type": "washing",
    "laundromatId": 1,
    "cyclePrice": 5.0,
    "fiwareRegistered": true
  }
]
```

---

### Create a new machine

**POST** `/api/machines/`

**Request Body:**

```json
{
  "type": "drying", //or 'washing'
  "laundromatId": 1,
  "cyclePrice": 3.5
}
```

**Response:**

```json
{
  "id": 6,
  "type": "drying", //or 'washing'
  "laundromatId": 1,
  "cyclePrice": 3.5,
  "fiwareRegistered": true
}
```

---

### Get machine by ID

**GET** `/api/machines/:id`

**Response:**

```json
{
  "id": 5,
  "type": "washing",
  "laundromatId": 1,
  "cyclePrice": 5.0,
  "fiwareRegistered": true
}
```

---

### Update machine

**PUT** `/api/machines/:id`

**Request Body:**

```json
{
  "type": "drying", //or 'washing'
  "laundromatId": 1,
  "cyclePrice": 4.0
}
```

**Response:**

```json
{
  "id": 5,
  "type": "drying", //or 'washing'
  "laundromatId": 1,
  "cyclePrice": 4.0,
  "fiwareRegistered": true
}
```

---

### Delete machine

**DELETE** `/api/machines/:id`

**Response:**

```json
{
  "id": 5,
  "type": "washing",
  "laundromatId": 1,
  "cyclePrice": 5.0,
  "fiwareRegistered": true
}
```

---

### Get machine availability

**GET** `/api/machines/:id/availability`

**Response:**

```json
{
  "available": true
}
```

---

## Bookings

### Get all bookings

**GET** `/api/bookings/`

**Response:**

```json
[
  {
    "id": 101,
    "userId": 1,
    "machineId": 5,
    "start": "2026-01-01 10:00:00",
    "end": "2026-01-01 11:00:00"
  }
]
```

---

### Create a new booking

**POST** `/api/bookings/`

**Request Body:**

```json
{
  "userId": 1,
  "machineId": 5,
  "startDate": "2026-01-01 10:00:00",
  "endDate": "2026-01-01 11:00:00"
}
```

**Response:**

```json
{
  "id": 101,
  "userId": 1,
  "machineId": 5,
  "start": "2026-01-01 10:00:00",
  "end": "2026-01-01 11:00:00"
}
```

---

### Get booking by ID

**GET** `/api/bookings/:id`

**Response:**

```json
{
  "id": 101,
  "userId": 1,
  "machineId": 5,
  "start": "2026-01-01 10:00:00",
  "end": "2026-01-01 11:00:00",
  "booker": {
    "id": 1,
    "name": "John Doe",
    "email": "john@example.com"
  },
  "machine": {
    "id": 5,
    "type": "Washing Machine",
    "laundromat": {
      "id": 1,
      "name": "Downtown Laundry",
      "address": "123 Main St"
    }
  }
}
```

---

### Get all bookings for a laundromat

**GET** `/api/bookings/:laundromatId`

**URL Parameters:**

* `laundromatId` – Laundromat ID

**Response:**

```json
[
  {
    "id": 101,
    "userId": 1,
    "machineId": 5,
    "start": "2026-01-01 10:00:00",
    "end": "2026-01-01 11:00:00",
    "booker": {
      "id": 1,
      "name": "John Doe",
      "email": "john@example.com"
    },
    "machine": {
      "id": 5,
      "type": "Washing Machine",
      "laundromatId": 1
    }
  }
]
```

* Returns **all bookings for every machine in the laundromat**
