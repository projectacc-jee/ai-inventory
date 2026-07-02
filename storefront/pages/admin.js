import { useState } from 'react'

export default function Admin() {
  const [file, setFile] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState(null)
  const [preview, setPreview] = useState(null)

  const onChange = (e) => {
    setFile(e.target.files[0])
    setError(null)
    setPreview(null)
  }

  const upload = async () => {
    if (!file) return setError('Select a CSV file first')
    setUploading(true)
    setError(null)
    setPreview(null)

    const fd = new FormData()
    fd.append('file', file)

    try {
      const base = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:5000'
      const res = await fetch(`${base}/admin/upload`, {
        method: 'POST',
        body: fd
      })
      const data = await res.json()
      if (!res.ok) {
        setError(JSON.stringify(data))
      } else {
        setPreview(data.preview)
      }
    } catch (e) {
      setError(String(e))
    } finally {
      setUploading(false)
    }
  }

  return (
    <div>
      <h2 className="text-2xl font-semibold mb-4">Admin — Dataset Upload</h2>

      <div className="p-4 border rounded bg-white dark:bg-transparent">
        <label className="block mb-2">Upload Grocery CSV (must include required columns)</label>
        <input type="file" accept=".csv" onChange={onChange} />
        <div className="mt-4 flex gap-2">
          <button onClick={upload} className="px-4 py-2 bg-[#1f2937] text-white rounded" disabled={uploading}>
            {uploading ? 'Uploading…' : 'Replace dataset'}
          </button>
          <button onClick={() => { setFile(null); setPreview(null); setError(null) }} className="px-4 py-2 border rounded">Reset</button>
        </div>

        {error && (
          <div className="mt-4 text-red-500 whitespace-pre-wrap">{typeof error === 'string' ? error : JSON.stringify(error, null, 2)}</div>
        )}

        {preview && (
          <div className="mt-4">
            <h3 className="font-medium mb-2">Preview (first 5 rows)</h3>
            <div className="overflow-auto max-h-64 border rounded p-2">
              <table className="table-auto w-full text-sm">
                <thead>
                  <tr>
                    {Object.keys(preview[0] || {}).map((k) => (
                      <th key={k} className="text-left pr-2">{k}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {preview.map((row, i) => (
                    <tr key={i} className="odd:bg-gray-50 dark:odd:bg-gray-900">
                      {Object.keys(preview[0]).map((k) => (
                        <td key={k} className="pr-2">{String(row[k])}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
