interface Props {
  label: string;
  value: number | string;
  color?: string;
}

export default function StatsCard({ label, value, color = "blue" }: Props) {
  const colors: Record<string, string> = {
    blue: "border-blue-500 bg-blue-50",
    green: "border-green-500 bg-green-50",
    red: "border-red-500 bg-red-50",
    yellow: "border-yellow-500 bg-yellow-50",
  };

  return (
    <div
      className={`rounded-lg border-l-4 p-4 shadow-sm bg-white ${colors[color] || colors.blue}`}
    >
      <p className="text-sm text-gray-500">{label}</p>
      <p className="text-2xl font-bold text-gray-900 mt-1">{value}</p>
    </div>
  );
}
