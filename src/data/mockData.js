import {
  Lightbulb,
  Activity,
  Target,
  TrendingUp,
} from "lucide-react";

// Monthly idea analysis data
export const ideaTrend = [
  { month: "May", ideas: 18, approved: 10 },
  { month: "Jun", ideas: 25, approved: 15 },
  { month: "Jul", ideas: 22, approved: 14 },
  { month: "Aug", ideas: 34, approved: 22 },
  { month: "Sep", ideas: 29, approved: 20 },
  { month: "Oct", ideas: 42, approved: 30 },
];

// Category performance
export const categoryData = [
  { name: "Technology", score: 86 },
  { name: "Education", score: 78 },
  { name: "Finance", score: 72 },
  { name: "Healthcare", score: 65 },
  { name: "Lifestyle", score: 58 },
];

// Idea verdict distribution
export const verdictData = [
  { name: "Build", value: 48, color: "#8b5cf6" },
  { name: "Improve", value: 32, color: "#38bdf8" },
  { name: "Research", value: 20, color: "#fbbf24" },
];

// Sample review data
export const reviewData = [
  {
    name: "Smart Expense Tracker",
    source: "Google Play",
    rating: 4.5,
    sentiment: "Positive",
    text: "Easy to use and helps me manage my monthly expenses.",
  },
  {
    name: "Study Planner",
    source: "Google Play",
    rating: 3.2,
    sentiment: "Neutral",
    text: "Good features, but the interface could be improved.",
  },
  {
    name: "Food Delivery App",
    source: "Google Play",
    rating: 2.1,
    sentiment: "Negative",
    text: "The app sometimes crashes during checkout.",
  },
  {
    name: "Fitness Companion",
    source: "Google Play",
    rating: 4.7,
    sentiment: "Positive",
    text: "Useful tracking features and a clean interface.",
  },
];

// Dashboard statistics
export const stats = [
  {
    title: "Total Ideas",
    value: "248",
    change: "+12.8%",
    up: true,
    icon: Lightbulb,
    color: "purple",
  },
  {
    title: "Ideas Analyzed",
    value: "186",
    change: "+8.4%",
    up: true,
    icon: Activity,
    color: "blue",
  },
  {
    title: "Average Score",
    value: "78.6",
    change: "+5.2%",
    up: true,
    icon: Target,
    color: "green",
  },
  {
    title: "Build Potential",
    value: "48%",
    change: "-2.1%",
    up: false,
    icon: TrendingUp,
    color: "orange",
  },
];

// Project matching data
export const projects = [
  {
    name: "AI Study Assistant",
    category: "Education",
    score: 94,
    status: "Strong match",
  },
  {
    name: "Smart Expense Tracker",
    category: "Finance",
    score: 87,
    status: "Strong match",
  },
  {
    name: "Fitness Companion",
    category: "Health & Fitness",
    score: 76,
    status: "Good match",
  },
  {
    name: "Local Service Finder",
    category: "Lifestyle",
    score: 69,
    status: "Potential match",
  },
];

// Review sentiment distribution
export const sentimentData = [
  { name: "Positive", value: 62 },
  { name: "Neutral", value: 23 },
  { name: "Negative", value: 15 },
];
