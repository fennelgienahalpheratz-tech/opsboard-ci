import { useEffect, useState } from "react";
import client from "../api/client";

export default function Bookings() {
  const [bookings, setBookings] = useState([]);
  const [form, setForm] = useState({ resource_name: "", start_time: "", end_time: "", notes: "" });
  const [error, setError] = useState("");

  useEffect(() => {
    fetchBookings();
  }, []);

  async function fetchBookings() {
    const res = await client.get("/bookings/");
    setBookings(res.data);
  }

  async function handleCreate(e) {
    e.preventDefault();
    setError("");
    try {
      await client.post("/bookings/", form);
      setForm({ resource_name: "", start_time: "", end_time: "", notes: "" });
      fetchBookings();
    } catch (err) {
      // 409 means the backend caught an overlapping booking for the
      // same resource — surfaced directly rather than a generic error.
      setError(err.response?.data?.detail || "Could not create booking.");
    }
  }

  async function handleCancel(id) {
    await client.delete(`/bookings/${id}`);
    fetchBookings();
  }

  return (
    <div className="bookings-page">
      <h1>Resource Bookings</h1>

      <form onSubmit={handleCreate} className="booking-form">
        <input
          placeholder="Resource name (e.g. Meeting Room A)"
          value={form.resource_name}
          onChange={(e) => setForm({ ...form, resource_name: e.target.value })}
          required
        />
        <input
          type="datetime-local"
          value={form.start_time}
          onChange={(e) => setForm({ ...form, start_time: e.target.value })}
          required
        />
        <input
          type="datetime-local"
          value={form.end_time}
          onChange={(e) => setForm({ ...form, end_time: e.target.value })}
          required
        />
        <input
          placeholder="Notes (optional)"
          value={form.notes}
          onChange={(e) => setForm({ ...form, notes: e.target.value })}
        />
        <button type="submit">Book</button>
      </form>
      {error && <p className="error">{error}</p>}

      <ul className="booking-list">
        {bookings.map((b) => (
          <li key={b.id}>
            <strong>{b.resource_name}</strong> — {new Date(b.start_time).toLocaleString()} to{" "}
            {new Date(b.end_time).toLocaleString()}
            <button onClick={() => handleCancel(b.id)}>Cancel</button>
          </li>
        ))}
      </ul>
    </div>
  );
}
