import React, { useState, useEffect } from 'react'

export default function App() {
  const [activeTab, setActiveTab] = useState('clinician') // 'clinician' or 'pantry'
  
  // State for Clinician Portal
  const [patients, setPatients] = useState([])
  const [selectedPatientId, setSelectedPatientId] = useState('')
  const [q1, setQ1] = useState('Often true')
  const [q2, setQ2] = useState('Never true')
  const [screeningResult, setScreeningResult] = useState(null)
  const [screeningLoading, setScreeningLoading] = useState(false)

  // Matching constraints
  const [needsTransit, setNeedsTransit] = useState(false)
  const [householdSize, setHouseholdSize] = useState(2)
  const [dietaryNeed, setDietaryNeed] = useState('')
  const [urgent, setUrgent] = useState(false)
  
  const [rankedPantries, setRankedPantries] = useState([])
  const [matchLoading, setMatchLoading] = useState(false)

  // Referral creation modal state
  const [referringPantry, setReferringPantry] = useState(null)
  const [referralNotes, setReferralNotes] = useState('')
  const [referralSuccess, setReferralSuccess] = useState(null)
  const [referralLoading, setReferralLoading] = useState(false)

  // State for Pantry Partner Portal
  const [referrals, setReferrals] = useState([])
  const [referralsLoading, setReferralsLoading] = useState(false)
  const [fulfillingId, setFulfillingId] = useState(null)
  const [fulfillmentNote, setFulfillmentNote] = useState('')

  // Load patients on mount
  useEffect(() => {
    fetch('/api/patients')
      .then(res => res.json())
      .then(data => {
        if (Array.isArray(data) && data.length > 0) {
          setPatients(data)
          setSelectedPatientId(data[0].id)
        }
      })
      .catch(err => console.error("Error fetching patients:", err))
  }, [])

  // Load referrals when pantry tab is active
  useEffect(() => {
    if (activeTab === 'pantry') {
      loadReferrals()
    }
  }, [activeTab])

  const loadReferrals = () => {
    setReferralsLoading(true)
    fetch('/api/referrals')
      .then(res => res.json())
      .then(data => {
        if (Array.isArray(data)) {
          setReferrals(data)
        }
        setReferralsLoading(false)
      })
      .catch(err => {
        console.error("Error fetching referrals:", err)
        setReferralsLoading(false)
      })
  }

  const handleScreeningSubmit = (e) => {
    e.preventDefault()
    if (!selectedPatientId) return
    setScreeningLoading(true)
    setScreeningResult(null)

    fetch('/api/screenings', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        patient_id: selectedPatientId,
        q1: q1,
        q2: q2
      })
    })
      .then(res => res.json())
      .then(data => {
        setScreeningResult(data)
        setScreeningLoading(false)
        // Automatically fetch ranked pantries on screening submit
        handleMatchPantries(selectedPatientId)
      })
      .catch(err => {
        console.error("Error submitting screening:", err)
        setScreeningLoading(false)
      })
  }

  const handleMatchPantries = (patientIdOverride) => {
    const patId = patientIdOverride || selectedPatientId
    if (!patId) return
    setMatchLoading(true)

    fetch('/api/pantries/match', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        patient_id: patId,
        needs_transit: needsTransit,
        household_size: parseInt(householdSize, 10),
        dietary_need: dietaryNeed || null,
        urgent: urgent
      })
    })
      .then(res => res.json())
      .then(data => {
        if (Array.isArray(data)) {
          setRankedPantries(data)
        }
        setMatchLoading(false)
      })
      .catch(err => {
        console.error("Error matching pantries:", err)
        setMatchLoading(false)
      })
  }

  const handleCreateReferral = (e) => {
    e.preventDefault()
    if (!selectedPatientId || !referringPantry) return
    setReferralLoading(true)
    setReferralSuccess(null)

    fetch('/api/referrals', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        patient_id: selectedPatientId,
        organization_id: referringPantry.id,
        notes: referralNotes || "Food insecurity referral generated via SDOH Navigator."
      })
    })
      .then(res => res.json())
      .then(data => {
        setReferralSuccess(data)
        setReferralLoading(false)
        setReferralNotes('')
      })
      .catch(err => {
        console.error("Error creating referral:", err)
        setReferralLoading(false)
      })
  }

  const handleFulfillReferral = (referralId) => {
    if (!fulfillmentNote) return

    fetch(`/api/referrals/${referralId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        status: 'completed',
        note: fulfillmentNote
      })
    })
      .then(res => res.json())
      .then(data => {
        setFulfillingId(null)
        setFulfillmentNote('')
        loadReferrals()
      })
      .catch(err => console.error("Error fulfilling referral:", err))
  }

  const selectedPatient = patients.find(p => p.id === selectedPatientId)

  return (
    <div className="min-h-screen bg-gray-50 text-gray-800">
      {/* Header */}
      <header className="bg-emerald-700 text-white shadow-md">
        <div className="max-w-7xl mx-auto px-4 py-4 flex flex-col md:flex-row justify-between items-center">
          <div>
            <h1 className="text-2xl font-bold">SDOH Closed-Loop Referral Navigator</h1>
            <p className="text-emerald-100 text-sm">Food Insecurity Screening, ML Pantry Matching & Referral Management</p>
          </div>
          <div className="mt-4 md:mt-0 flex space-x-2">
            <button
              onClick={() => setActiveTab('clinician')}
              className={`px-4 py-2 rounded-lg font-medium transition ${activeTab === 'clinician' ? 'bg-white text-emerald-800 shadow' : 'bg-emerald-800 text-emerald-100 hover:bg-emerald-600'}`}
            >
              Clinician Portal
            </button>
            <button
              onClick={() => setActiveTab('pantry')}
              className={`px-4 py-2 rounded-lg font-medium transition ${activeTab === 'pantry' ? 'bg-white text-emerald-800 shadow' : 'bg-emerald-800 text-emerald-100 hover:bg-emerald-600'}`}
            >
              Pantry Partner Portal
            </button>
          </div>
        </div>
      </header>

      {/* Main Container */}
      <main className="max-w-7xl mx-auto px-4 py-8">
        {activeTab === 'clinician' ? (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            {/* Left Column: Patient & Screening */}
            <div className="space-y-6 lg:col-span-1">
              {/* Patient Selector */}
              <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-200">
                <h2 className="text-lg font-semibold text-gray-900 mb-4">1. Select Patient</h2>
                <label className="block text-sm font-medium text-gray-700 mb-1">Active Patient</label>
                <select
                  value={selectedPatientId}
                  onChange={(e) => setSelectedPatientId(e.target.value)}
                  className="w-full border border-gray-300 rounded-lg p-2.5 bg-white text-gray-800 focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                >
                  {patients.map(p => (
                    <option key={p.id} value={p.id}>
                      {p.name} ({p.address || 'No address'})
                    </option>
                  ))}
                </select>

                {selectedPatient && (
                  <div className="mt-4 p-3 bg-gray-50 rounded-lg text-sm space-y-1 border border-gray-100">
                    <p><span className="font-medium">DOB:</span> {selectedPatient.birthDate || 'N/A'}</p>
                    <p><span className="font-medium">Phone:</span> {selectedPatient.phone || 'N/A'}</p>
                    <p><span className="font-medium">Address:</span> {selectedPatient.address || 'N/A'}</p>
                  </div>
                )}
              </div>

              {/* Hunger Vital Sign Screener */}
              <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-200">
                <h2 className="text-lg font-semibold text-gray-900 mb-2">2. Hunger Vital Sign™ Screen</h2>
                <p className="text-xs text-gray-500 mb-4">LOINC 88122-7 & 88123-5 (2-item validated food insecurity tool)</p>
                
                <form onSubmit={handleScreeningSubmit} className="space-y-4">
                  <div>
                    <label className="block text-xs font-medium text-gray-700 mb-1">
                      Q1: Worried whether food would run out before getting money to buy more?
                    </label>
                    <select
                      value={q1}
                      onChange={(e) => setQ1(e.target.value)}
                      className="w-full border border-gray-300 rounded-lg p-2 text-sm bg-white"
                    >
                      <option value="Often true">Often true</option>
                      <option value="Sometimes true">Sometimes true</option>
                      <option value="Never true">Never true</option>
                    </select>
                  </div>

                  <div>
                    <label className="block text-xs font-medium text-gray-700 mb-1">
                      Q2: Food bought just didn't last and didn't have money to get more?
                    </label>
                    <select
                      value={q2}
                      onChange={(e) => setQ2(e.target.value)}
                      className="w-full border border-gray-300 rounded-lg p-2 text-sm bg-white"
                    >
                      <option value="Often true">Often true</option>
                      <option value="Sometimes true">Sometimes true</option>
                      <option value="Never true">Never true</option>
                    </select>
                  </div>

                  <button
                    type="submit"
                    disabled={screeningLoading}
                    className="w-full bg-emerald-600 hover:bg-emerald-700 text-white font-medium py-2.5 rounded-lg transition shadow-sm disabled:opacity-50"
                  >
                    {screeningLoading ? 'Submitting...' : 'Submit Screening & Screen'}
                  </button>
                </form>

                {screeningResult && (
                  <div className={`mt-4 p-4 rounded-lg border ${screeningResult.is_positive ? 'bg-red-50 border-red-200 text-red-800' : 'bg-green-50 border-green-200 text-green-800'}`}>
                    <p className="font-semibold text-sm">
                      Result: {screeningResult.is_positive ? 'Positive Screen (Food Insecure)' : 'Negative Screen'}
                    </p>
                    {screeningResult.condition_id && (
                      <p className="text-xs mt-1">Active Condition Z59.41 created/updated in FHIR.</p>
                    )}
                  </div>
                )}
              </div>
            </div>

            {/* Right Column: ML Pantry Matching & Recommendations */}
            <div className="space-y-6 lg:col-span-2">
              <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-200">
                <div className="flex flex-col md:flex-row justify-between items-start md:items-center mb-6 gap-4">
                  <div>
                    <h2 className="text-lg font-semibold text-gray-900">3. ML Pantry Matching & Ranking</h2>
                    <p className="text-xs text-gray-500">Scored on ZIP proximity, transit, capacity, dietary fit & weekend hours</p>
                  </div>
                  <button
                    onClick={() => handleMatchPantries()}
                    disabled={matchLoading}
                    className="bg-indigo-600 hover:bg-indigo-700 text-white px-4 py-2 rounded-lg text-sm font-medium transition shadow-sm disabled:opacity-50"
                  >
                    {matchLoading ? 'Ranking...' : 'Refresh Matches'}
                  </button>
                </div>

                {/* Constraints Toolbar */}
                <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4 p-4 bg-gray-50 rounded-xl mb-6 border border-gray-100">
                  <div className="flex items-center space-x-2">
                    <input
                      type="checkbox"
                      id="transit"
                      checked={needsTransit}
                      onChange={(e) => setNeedsTransit(e.target.checked)}
                      className="rounded text-emerald-600 focus:ring-emerald-500 h-4 w-4"
                    />
                    <label htmlFor="transit" className="text-sm font-medium text-gray-700">Needs Transit</label>
                  </div>

                  <div>
                    <label className="block text-xs font-medium text-gray-700 mb-1">Household Size</label>
                    <input
                      type="number"
                      min="1"
                      max="15"
                      value={householdSize}
                      onChange={(e) => setHouseholdSize(e.target.value)}
                      className="w-full border border-gray-300 rounded-lg p-1.5 text-sm bg-white"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-medium text-gray-700 mb-1">Dietary Need</label>
                    <select
                      value={dietaryNeed}
                      onChange={(e) => setDietaryNeed(e.target.value)}
                      className="w-full border border-gray-300 rounded-lg p-1.5 text-sm bg-white"
                    >
                      <option value="">None / General</option>
                      <option value="halal">Halal</option>
                      <option value="kosher">Kosher</option>
                      <option value="vegan">Vegan</option>
                      <option value="gluten-free">Gluten-Free</option>
                    </select>
                  </div>

                  <div className="flex items-center space-x-2">
                    <input
                      type="checkbox"
                      id="urgent"
                      checked={urgent}
                      onChange={(e) => setUrgent(e.target.checked)}
                      className="rounded text-emerald-600 focus:ring-emerald-500 h-4 w-4"
                    />
                    <label htmlFor="urgent" className="text-sm font-medium text-gray-700">Urgent (Weekend)</label>
                  </div>
                </div>

                {/* Ranked Pantries List */}
                {matchLoading ? (
                  <div className="text-center py-12 text-gray-500">Calculating ML pantry recommendations...</div>
                ) : rankedPantries.length === 0 ? (
                  <div className="text-center py-12 text-gray-500">Click "Refresh Matches" or submit screening to view ranked food pantries.</div>
                ) : (
                  <div className="space-y-4">
                    {rankedPantries.map((pantry, index) => (
                      <div key={pantry.id} className="border border-gray-200 rounded-xl p-5 hover:shadow-md transition bg-white">
                        <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-2 mb-3">
                          <div>
                            <div className="flex items-center space-x-2">
                              <span className="bg-emerald-100 text-emerald-800 text-xs font-bold px-2.5 py-1 rounded-full">
                                #{index + 1} Match
                              </span>
                              <h3 className="text-base font-bold text-gray-900">{pantry.name}</h3>
                            </div>
                            <p className="text-xs text-gray-500 mt-0.5">{pantry.type} • {pantry.address}</p>
                          </div>
                          <div className="flex items-center space-x-3">
                            <div className="text-right">
                              <div className="text-lg font-black text-indigo-600">{pantry.match_score}%</div>
                              <div className="text-[10px] uppercase font-semibold text-gray-400">Match Score</div>
                            </div>
                            <button
                              onClick={() => setReferringPantry(pantry)}
                              className="bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-medium px-4 py-2 rounded-lg transition shadow-sm"
                            >
                              Refer Client
                            </button>
                          </div>
                        </div>

                        {/* Details & Match Reasons */}
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-4 pt-3 border-t border-gray-100 text-xs">
                          <div>
                            <p><span className="font-semibold text-gray-600">Phone:</span> {pantry.phone || 'N/A'}</p>
                            <p><span className="font-semibold text-gray-600">Max Household Size:</span> {pantry.max_household_size}</p>
                            <p><span className="font-semibold text-gray-600">Transit Accessible:</span> {pantry.transit_accessible ? 'Yes' : 'No'}</p>
                            <p><span className="font-semibold text-gray-600">Weekend Hours:</span> {pantry.weekend_hours ? 'Yes' : 'No'}</p>
                          </div>
                          <div>
                            <p className="font-semibold text-gray-700 mb-1">Explainable Match Reasons:</p>
                            <ul className="list-disc list-inside space-y-0.5 text-gray-600">
                              {pantry.match_reasons.map((reason, idx) => (
                                <li key={idx}>{reason}</li>
                              ))}
                            </ul>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        ) : (
          /* Pantry Partner Portal */
          <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-200">
            <div className="flex justify-between items-center mb-6">
              <div>
                <h2 className="text-xl font-bold text-gray-900">Pantry Partner Portal: Closed-Loop Referrals</h2>
                <p className="text-xs text-gray-500">View active client referrals and fulfill them with completion notes</p>
              </div>
              <button
                onClick={loadReferrals}
                className="bg-gray-100 hover:bg-gray-200 text-gray-700 px-4 py-2 rounded-lg text-sm font-medium transition"
              >
                Refresh Referrals
              </button>
            </div>

            {referralsLoading ? (
              <div className="text-center py-12 text-gray-500">Loading referrals from HAPI FHIR...</div>
            ) : referrals.length === 0 ? (
              <div className="text-center py-12 text-gray-500">No active or completed referrals found in FHIR server.</div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse text-sm">
                  <thead>
                    <tr className="bg-gray-50 border-b border-gray-200 text-xs font-semibold text-gray-600 uppercase">
                      <th className="p-3">Referral ID</th>
                      <th className="p-3">Patient</th>
                      <th className="p-3">Target Pantry</th>
                      <th className="p-3">Status</th>
                      <th className="p-3">Notes & History</th>
                      <th className="p-3 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {referrals.map(ref => (
                      <tr key={ref.id} className="hover:bg-gray-50">
                        <td className="p-3 font-mono text-xs text-gray-600">{ref.id}</td>
                        <td className="p-3 font-medium text-gray-900">{ref.patient_reference}</td>
                        <td className="p-3 text-gray-700">{ref.organization_reference}</td>
                        <td className="p-3">
                          <span className={`px-2.5 py-1 rounded-full text-xs font-bold ${ref.status === 'completed' ? 'bg-green-100 text-green-800' : 'bg-blue-100 text-blue-800'}`}>
                            {ref.status}
                          </span>
                        </td>
                        <td className="p-3 text-xs text-gray-600 max-w-xs truncate">
                          {ref.notes && ref.notes.join(' | ')}
                        </td>
                        <td className="p-3 text-right">
                          {ref.status !== 'completed' && (
                            fulfillingId === ref.id ? (
                              <div className="flex flex-col space-y-2 items-end">
                                <input
                                  type="text"
                                  placeholder="Fulfillment note (e.g. food box provided)"
                                  value={fulfillmentNote}
                                  onChange={(e) => setFulfillmentNote(e.target.value)}
                                  className="border border-gray-300 rounded p-1 text-xs w-64"
                                />
                                <div className="space-x-2">
                                  <button
                                    onClick={() => handleFulfillReferral(ref.id)}
                                    className="bg-green-600 hover:bg-green-700 text-white px-3 py-1 rounded text-xs font-medium"
                                  >
                                    Confirm Completed
                                  </button>
                                  <button
                                    onClick={() => setFulfillingId(null)}
                                    className="bg-gray-300 hover:bg-gray-400 text-gray-800 px-2 py-1 rounded text-xs"
                                  >
                                    Cancel
                                  </button>
                                </div>
                              </div>
                            ) : (
                              <button
                                onClick={() => setFulfillingId(ref.id)}
                                className="bg-emerald-600 hover:bg-emerald-700 text-white px-3 py-1.5 rounded-lg text-xs font-medium transition"
                              >
                                Mark Completed
                              </button>
                            )
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}
      </main>

      {/* Referral Modal */}
      {referringPantry && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-xl space-y-4">
            <h3 className="text-lg font-bold text-gray-900">Create Closed-Loop Referral</h3>
            <p className="text-xs text-gray-500">
              Generating a FHIR ServiceRequest (status: active, intent: order) for <span className="font-semibold text-gray-800">{selectedPatient?.name}</span> to <span className="font-semibold text-gray-800">{referringPantry.name}</span>.
            </p>

            <form onSubmit={handleCreateReferral} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-gray-700 mb-1">Referral Notes / Instructions</label>
                <textarea
                  rows="3"
                  value={referralNotes}
                  onChange={(e) => setReferralNotes(e.target.value)}
                  placeholder="Client needs emergency food boxes and delivery assistance..."
                  className="w-full border border-gray-300 rounded-lg p-2.5 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                />
              </div>

              {referralSuccess && (
                <div className="p-3 bg-green-50 border border-green-200 text-green-800 rounded-lg text-xs">
                  Referral created successfully! ID: <span className="font-mono">{referralSuccess.referral_id}</span> (Status: {referralSuccess.status})
                </div>
              )}

              <div className="flex justify-end space-x-3 pt-2">
                <button
                  type="button"
                  onClick={() => { setReferringPantry(null); setReferralSuccess(null); }}
                  className="px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-lg text-sm font-medium transition"
                >
                  Close
                </button>
                <button
                  type="submit"
                  disabled={referralLoading || referralSuccess}
                  className="px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-sm font-medium transition shadow-sm disabled:opacity-50"
                >
                  {referralLoading ? 'Submitting...' : 'Submit Referral'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
