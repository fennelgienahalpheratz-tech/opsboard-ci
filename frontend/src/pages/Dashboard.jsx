import { useEffect, useState } from "react";
import client from "../api/client";

export default function Dashboard() {
  const [summary, setSummary] = useState([]);
  const [file, setFile] = useState(null);
  const [uploadStatus, setUploadStatus] = useState("");

  useEffect(() => {
    fetchSummary();
  }, []);

  async function fetchSummary() {
    const res = await client.get("/sales/summary");
    setSummary(res.data);
  }

  async function handleUpload(e) {
    e.preventDefault();
    if (!file) return;

    const formData = new FormData();
    formData.append("file", file);

    setUploadStatus("Uploading...");
    try {
      const res = await client.post("/sales/upload", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setUploadStatus(`Inserted ${res.data.inserted} rows, skipped ${res.data.skipped}.`);
      fetchSummary();
    } catch (err) {
      setUploadStatus("Upload failed. Check the CSV format.");
    }
  }

  const totalRevenue = summary.reduce((sum, r) => sum + r.total_amount, 0);

  return (
    <div className="dashboard">
      <h1>Sales Dashboard</h1>

      <section className="upload-section">
        <h2>Upload sales CSV</h2>
        <form onSubmit={handleUpload}>
          <input type="file" accept=".csv" onChange={(e) => setFile(e.target.files[0])} />
          <button type="submit">Upload</button>
        </form>
        {uploadStatus && <p>{uploadStatus}</p>}
      </section>

      <section className="summary-section">
        <h2>Revenue by region (total: {totalRevenue.toLocaleString()})</h2>
        <table>
          <thead>
            <tr>
              <th>Region</th>
              <th>Total amount</th>
              <th>Record count</th>
            </tr>
          </thead>
          <tbody>
            {summary.map((row) => (
              <tr key={row.region}>
                <td>{row.region}</td>
                <td>{row.total_amount.toLocaleString()}</td>
                <td>{row.record_count}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
